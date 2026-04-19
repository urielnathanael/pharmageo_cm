// ============================================================
// PharmaGeo CM — audit-logs.component.ts  v6.0
// Journal d'Audit Système — Super Admin uniquement
// Maquette : image 65_superadmin_audit_log
// ============================================================
// Layout : split 60/40 — table gauche · panel détail droit sticky
// Features :
//   • Pagination serveur (limit 50)
//   • Filtres réactifs : user · action · module · date range
//   • Tri colonne (click header)
//   • Badge couleur par catégorie d'action
//   • Panel détail avec JSON diff (ancienne ↔ nouvelle valeur)
//   • Export PDF (via bouton panel) + Export CSV (toolbar)
//   • Bannière immutabilité (immuable / lecture seule)
//   • Skeleton loading · état vide · gestion erreur
// ============================================================

import {
  Component, OnInit, OnDestroy, signal, computed,
  inject, ChangeDetectionStrategy, ChangeDetectorRef,
} from '@angular/core';
import { DatePipe, DecimalPipe, JsonPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Subject, debounceTime, distinctUntilChanged, takeUntil } from 'rxjs';

import { ApiService }   from '../../core/services/api.service';
import { ToastService } from '../../core/services/toast.service';
import {
  AuditLogEntry,
  AuditLogResponse,
  AuditFilters,
  SortState,
  getActionCategory,
  getInitials,
  maskIp,
} from './audit-log.model';

// ── Constantes ────────────────────────────────────────────
const PER_PAGE     = 50;
const SYSTEM_VERSION = 'SYSTEM LEDGER V2.1.04';
const DEBOUNCE_MS  = 380;

@Component({
  selector: 'app-audit-logs',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [DatePipe, DecimalPipe, JsonPipe, FormsModule],

  // ── TEMPLATE ─────────────────────────────────────────────
  template: `
<!-- ═══════════════════════════════════════════════════════
     BANNIÈRE IMMUTABILITÉ
════════════════════════════════════════════════════════════ -->
<div class="al-immutable-banner">
  <div class="al-immutable-banner__left">
    <span class="material-symbols-outlined">gavel</span>
    <span class="al-immutable-banner__msg">
      Ces données sont immuables. Toute modification est tracée et interdite.
    </span>
  </div>
  <span class="al-immutable-banner__version">{{ SYSTEM_VERSION }}</span>
</div>

<!-- ═══════════════════════════════════════════════════════
     PAGE HEADER
════════════════════════════════════════════════════════════ -->
<div class="page-container">
  <div class="al-page-header">
    <div class="al-page-header__left">
      <h1 class="al-page-title">Journal d'Audit Système</h1>
      <p class="al-page-subtitle">
        Accès exclusif — Level 4 Super Admin
      </p>
    </div>

    <div class="al-page-header__actions">
      <!-- Export CSV global -->
      <button
        class="pg-btn pg-btn--secondary pg-btn--sm"
        (click)="exportCsv()"
        [disabled]="exporting()"
        title="Exporter tous les logs filtrés en CSV"
      >
        <span class="material-symbols-outlined">download</span>
        CSV
      </button>

      <!-- Badge niveau -->
      <span class="al-level-badge">
        <span class="pg-status-dot pg-status-dot--active"></span>
        LEVEL 4 · SUPERADMIN
      </span>
    </div>
  </div>

  <!-- ═══════════════════════════════════════════════════════
       BARRE DE FILTRES
  ════════════════════════════════════════════════════════════ -->
  <div class="al-filters">
    <!-- Recherche utilisateur -->
    <div class="al-filter-field al-filter-field--lg">
      <span class="material-symbols-outlined al-filter-field__icon">person_search</span>
      <input
        class="pg-input pg-input--with-icon al-filter-input"
        placeholder="Utilisateur (nom ou email)…"
        [(ngModel)]="filters.user"
        (ngModelChange)="onFilterChange()"
        autocomplete="off"
      />
    </div>

    <!-- Action -->
    <div class="al-filter-field">
      <span class="material-symbols-outlined al-filter-field__icon">bolt</span>
      <input
        class="pg-input pg-input--with-icon al-filter-input"
        placeholder="Action (UPDATE, DELETE…)"
        [(ngModel)]="filters.action"
        (ngModelChange)="onFilterChange()"
        autocomplete="off"
      />
    </div>

    <!-- Module -->
    <div class="al-filter-field">
      <span class="material-symbols-outlined al-filter-field__icon">grid_view</span>
      <input
        class="pg-input pg-input--with-icon al-filter-input"
        placeholder="Module (Prescription…)"
        [(ngModel)]="filters.module"
        (ngModelChange)="onFilterChange()"
        autocomplete="off"
      />
    </div>

    <!-- Date range -->
    <div class="al-filter-field al-filter-field--date">
      <span class="material-symbols-outlined al-filter-field__icon">calendar_today</span>
      <input
        class="pg-input pg-input--with-icon al-filter-input"
        type="date"
        [(ngModel)]="filters.from"
        (ngModelChange)="onFilterChange()"
        title="Depuis"
      />
    </div>

    <div class="al-filter-field al-filter-field--date">
      <span class="material-symbols-outlined al-filter-field__icon">event</span>
      <input
        class="pg-input pg-input--with-icon al-filter-input"
        type="date"
        [(ngModel)]="filters.to"
        (ngModelChange)="onFilterChange()"
        title="Jusqu'à"
      />
    </div>

    <!-- Actions filtres -->
    <button
      class="pg-btn pg-btn--primary pg-btn--sm"
      (click)="applyFilters()"
      title="Appliquer les filtres"
    >
      <span class="material-symbols-outlined">search</span>
      Filtrer
    </button>

    <button
      class="pg-btn pg-btn--ghost pg-btn--sm"
      (click)="resetFilters()"
      [class.al-btn--dim]="!hasActiveFilters()"
      title="Réinitialiser les filtres"
    >
      <span class="material-symbols-outlined">restart_alt</span>
    </button>
  </div>

  <!-- ═══════════════════════════════════════════════════════
       LAYOUT PRINCIPAL : TABLE + PANEL DÉTAIL
  ════════════════════════════════════════════════════════════ -->
  <div class="al-layout" [class.al-layout--panel-open]="selectedLog() !== null">

    <!-- ──────────────────────────────────────────────────────
         COLONNE GAUCHE : TABLE
    ─────────────────────────────────────────────────────── -->
    <div class="al-table-col">

      <!-- Header table -->
      <div class="al-table-header">
        <div class="al-table-header__left">
          <span class="al-table-header__title">Journal d'Audit Système</span>
          <span class="al-entries-badge">
            @if (loading()) {
              <span class="pg-spinner pg-spinner--sm"></span>
            } @else {
              {{ total() | number }} ENTRÉE{{ total() > 1 ? 'S' : '' }}
            }
          </span>
        </div>

        <div class="al-table-header__right">
          <!-- Indicateur de filtre actif -->
          @if (hasActiveFilters()) {
            <span class="al-active-filter-pill">
              <span class="material-symbols-outlined">filter_alt</span>
              Filtrés
            </span>
          }
        </div>
      </div>

      <!-- ── SKELETON ────────────────────────────────────── -->
      @if (loading()) {
        <div class="al-skeleton-wrapper">
          @for (i of skeletonRows; track i) {
            <div class="al-skeleton-row">
              <div class="al-skel al-skel--avatar"></div>
              <div class="al-skel al-skel--name"></div>
              <div class="al-skel al-skel--badge"></div>
              <div class="al-skel al-skel--text"></div>
              <div class="al-skel al-skel--text al-skel--short"></div>
            </div>
          }
        </div>
      }

      <!-- ── TABLE ───────────────────────────────────────── -->
      @if (!loading()) {
        <div class="table-wrapper al-table-wrapper">
          <table class="data-table al-table">

            <!-- THEAD avec tri -->
            <thead>
              <tr>
                <th
                  class="al-th al-th--sortable"
                  [class.al-th--sorted]="sort().column === 'user_name'"
                  (click)="toggleSort('user_name')"
                  title="Trier par utilisateur"
                >
                  UTILISATEUR
                  <span class="al-sort-icon material-symbols-outlined">
                    {{ sortIconFor('user_name') }}
                  </span>
                </th>

                <th
                  class="al-th al-th--sortable"
                  [class.al-th--sorted]="sort().column === 'action'"
                  (click)="toggleSort('action')"
                  title="Trier par action"
                >
                  ACTION
                  <span class="al-sort-icon material-symbols-outlined">
                    {{ sortIconFor('action') }}
                  </span>
                </th>

                <th
                  class="al-th al-th--sortable"
                  [class.al-th--sorted]="sort().column === 'module'"
                  (click)="toggleSort('module')"
                  title="Trier par module"
                >
                  MODULE
                  <span class="al-sort-icon material-symbols-outlined">
                    {{ sortIconFor('module') }}
                  </span>
                </th>

                <th
                  class="al-th al-th--sortable"
                  [class.al-th--sorted]="sort().column === 'created_at'"
                  (click)="toggleSort('created_at')"
                  title="Trier par date"
                >
                  DATE
                  <span class="al-sort-icon material-symbols-outlined">
                    {{ sortIconFor('created_at') }}
                  </span>
                </th>

                <th class="al-th hide-mobile">IP</th>
              </tr>
            </thead>

            <!-- TBODY -->
            <tbody>
              @for (log of logs(); track log.id) {
                <tr
                  class="al-tr"
                  [class.al-tr--selected]="selectedLog()?.id === log.id"
                  [class.al-tr--critical]="isCritical(log.action)"
                  (click)="selectLog(log)"
                  tabindex="0"
                  (keydown.enter)="selectLog(log)"
                  (keydown.space)="selectLog(log)"
                  [attr.aria-selected]="selectedLog()?.id === log.id"
                >
                  <!-- Utilisateur : avatar initiales + nom -->
                  <td class="al-td al-td--user">
                    <div class="al-user-cell">
                      <div
                        class="al-avatar"
                        [class]="'al-avatar--' + getRoleClass(log.user_role)"
                        [title]="log.user_email"
                      >
                        {{ getInitials(log.user_name) }}
                      </div>
                      <div class="al-user-info">
                        <span class="al-user-name">{{ log.user_name }}</span>
                        <span class="al-user-role">{{ log.user_role }}</span>
                      </div>
                    </div>
                  </td>

                  <!-- Action : badge coloré -->
                  <td class="al-td">
                    <span
                      class="al-action-badge"
                      [class]="'al-action-badge--' + getActionCategory(log.action)"
                      [title]="log.description ?? log.action"
                    >
                      {{ log.action }}
                    </span>
                  </td>

                  <!-- Module -->
                  <td class="al-td al-td--module">
                    <span class="al-module-chip">{{ log.module }}</span>
                  </td>

                  <!-- Date -->
                  <td class="al-td al-td--date">
                    <div class="al-date-cell">
                      <span class="al-date-main">{{ log.created_at | date:'dd/MM/yyyy' }}</span>
                      <span class="al-date-time">{{ log.created_at | date:'HH:mm:ss' }}</span>
                    </div>
                  </td>

                  <!-- IP masquée (sécurité) -->
                  <td class="al-td al-td--ip hide-mobile">
                    <code class="al-ip-code">{{ maskIp(log.ip_address) }}</code>
                  </td>
                </tr>
              } @empty {
                <tr>
                  <td colspan="5" class="al-td--empty">
                    <div class="pg-empty">
                      <div class="pg-empty__icon">
                        <span class="material-symbols-outlined">manage_search</span>
                      </div>
                      <p class="pg-empty__title">Aucun log trouvé</p>
                      <p class="pg-empty__desc">
                        Essayez d'élargir les filtres ou la plage de dates.
                      </p>
                      <button class="pg-btn pg-btn--ghost pg-btn--sm" (click)="resetFilters()">
                        <span class="material-symbols-outlined">restart_alt</span>
                        Réinitialiser les filtres
                      </button>
                    </div>
                  </td>
                </tr>
              }
            </tbody>

          </table>
        </div>

        <!-- ── PAGINATION ──────────────────────────────── -->
        @if (totalPages() > 1) {
          <nav class="al-pagination" aria-label="Pagination du journal d'audit">
            <!-- Précédent -->
            <button
              class="al-page-btn"
              [disabled]="page() === 1"
              (click)="changePage(page() - 1)"
              aria-label="Page précédente"
            >
              <span class="material-symbols-outlined">chevron_left</span>
            </button>

            <!-- Numéros de pages (fenêtre glissante) -->
            @for (p of visiblePages(); track p) {
              @if (p === -1) {
                <span class="al-page-sep">…</span>
              } @else {
                <button
                  class="al-page-btn"
                  [class.al-page-btn--active]="p === page()"
                  (click)="changePage(p)"
                  [attr.aria-current]="p === page() ? 'page' : null"
                >
                  {{ p }}
                </button>
              }
            }

            <!-- Suivant -->
            <button
              class="al-page-btn"
              [disabled]="page() === totalPages()"
              (click)="changePage(page() + 1)"
              aria-label="Page suivante"
            >
              <span class="material-symbols-outlined">chevron_right</span>
            </button>

            <!-- Info page -->
            <span class="al-page-info">
              Page {{ page() }} / {{ totalPages() }}
              &nbsp;·&nbsp;
              {{ total() | number }} entrées
            </span>
          </nav>
        }
      }

    </div><!-- /al-table-col -->

    <!-- ──────────────────────────────────────────────────────
         COLONNE DROITE : PANEL DÉTAIL
    ─────────────────────────────────────────────────────── -->
    @if (selectedLog(); as log) {
      <aside class="al-detail-panel" role="complementary" aria-label="Détail de la modification">

        <!-- Panel Header -->
        <div class="al-detail-header">
          <div class="al-detail-header__left">
            <h2 class="al-detail-title">Détail de la modification</h2>
          </div>
          <div class="al-detail-header__right">
            <code class="al-trx-id">{{ log.transaction_id ?? ('#TRX-' + log.id.slice(0, 8).toUpperCase()) }}</code>
            <button
              class="al-panel-close"
              (click)="closePanel()"
              title="Fermer le panneau"
              aria-label="Fermer le panneau de détail"
            >
              <span class="material-symbols-outlined">close</span>
            </button>
          </div>
        </div>

        <!-- Metadata : Timestamp + Event Source -->
        <div class="al-detail-meta">
          <div class="al-meta-item">
            <span class="al-meta-label">TIMESTAMP</span>
            <span class="al-meta-value">{{ log.created_at | date:'yyyy-MM-dd HH:mm:ss.SSS' }}</span>
          </div>
          <div class="al-meta-item">
            <span class="al-meta-label">EVENT SOURCE</span>
            <span class="al-meta-value">{{ log.event_source ?? 'Clinical_API_v3' }}</span>
          </div>
        </div>

        <hr class="pg-sep">

        <!-- Bloc ANCIENNE VALEUR (diff rouge) -->
        @if (log.old_value) {
          <div class="al-diff-block al-diff-block--old">
            <div class="al-diff-block__header">
              <span class="al-diff-dot al-diff-dot--old material-symbols-outlined">remove_circle</span>
              <span class="al-diff-label">ANCIENNE VALEUR</span>
            </div>
            <pre class="al-diff-code al-diff-code--old"><code>{{ log.old_value | json }}</code></pre>
          </div>
        } @else {
          <div class="al-diff-block al-diff-block--old al-diff-block--empty">
            <div class="al-diff-block__header">
              <span class="al-diff-dot al-diff-dot--old material-symbols-outlined">remove_circle</span>
              <span class="al-diff-label">ANCIENNE VALEUR</span>
            </div>
            <p class="al-diff-none">— Aucune valeur précédente —</p>
          </div>
        }

        <!-- Bloc NOUVELLE VALEUR (diff vert) -->
        @if (log.new_value) {
          <div class="al-diff-block al-diff-block--new">
            <div class="al-diff-block__header">
              <span class="al-diff-dot al-diff-dot--new material-symbols-outlined">add_circle</span>
              <span class="al-diff-label">NOUVELLE VALEUR</span>
            </div>
            <pre class="al-diff-code al-diff-code--new"><code>{{ log.new_value | json }}</code></pre>
          </div>
        } @else {
          <div class="al-diff-block al-diff-block--new al-diff-block--empty">
            <div class="al-diff-block__header">
              <span class="al-diff-dot al-diff-dot--new material-symbols-outlined">add_circle</span>
              <span class="al-diff-label">NOUVELLE VALEUR</span>
            </div>
            <p class="al-diff-none">— Entrée supprimée / log terminal —</p>
          </div>
        }

        <!-- Sécurité : Authorization + Integrity Hash -->
        <div class="al-security-row">
          <div class="al-security-card">
            <span class="al-security-card__label">AUTHORIZATION</span>
            <span class="al-security-card__value al-security-card__value--green">
              {{ log.auth_method ?? 'Bearer Token' }}
            </span>
            @if (log.signature_verified !== false) {
              <span class="al-security-card__value al-security-card__value--green">
                <span class="material-symbols-outlined" style="font-size:14px">verified</span>
                Signature Verified
              </span>
            } @else {
              <span class="al-security-card__value al-security-card__value--red">
                <span class="material-symbols-outlined" style="font-size:14px">gpp_bad</span>
                Signature Failed
              </span>
            }
          </div>

          <div class="al-security-card">
            <span class="al-security-card__label">INTEGRITY HASH</span>
            <code class="al-hash-code">
              {{ formatHash(log.integrity_hash) }}
            </code>
          </div>
        </div>

        <!-- CTA : Exporter rapport PDF -->
        <button
          class="pg-btn pg-btn--primary pg-btn--full al-export-btn"
          (click)="exportPdf(log)"
          [disabled]="exporting()"
          [class.pg-btn--loading]="exporting()"
        >
          <span class="material-symbols-outlined">picture_as_pdf</span>
          {{ exporting() ? 'Génération…' : 'Exporter le rapport PDF' }}
        </button>

      </aside>
    } @else {
      <!-- Placeholder panel vide (quand rien n'est sélectionné) -->
      <aside class="al-detail-panel al-detail-panel--placeholder">
        <div class="al-panel-placeholder">
          <span class="material-symbols-outlined al-panel-placeholder__icon">receipt_long</span>
          <p class="al-panel-placeholder__title">Sélectionnez un log</p>
          <p class="al-panel-placeholder__desc">
            Cliquez sur une entrée du journal pour afficher le détail de la modification,
            la valeur avant/après et les métadonnées de sécurité.
          </p>
        </div>
      </aside>
    }

  </div><!-- /al-layout -->
</div><!-- /page-container -->
  `,

  // ── STYLES ───────────────────────────────────────────────
  styles: [`

/* ══════════════════════════════════════════════════════════
   BANNIÈRE IMMUTABILITÉ
══════════════════════════════════════════════════════════ */
.al-immutable-banner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  padding: 0.875rem 1.5rem;
  background: linear-gradient(135deg,
    rgba(139, 30, 30, 0.55) 0%,
    rgba(100, 20, 20, 0.45) 100%
  );
  border-bottom: 1px solid rgba(255, 132, 128, 0.25);
  backdrop-filter: blur(8px);
}

.al-immutable-banner__left {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  color: #ffb3b0;
  font-size: 0.875rem;
  font-weight: 500;

  .material-symbols-outlined {
    font-size: 20px;
    color: var(--pg-error, #ff8480);
  }
}

.al-immutable-banner__msg {
  color: #f0c0be;
  font-weight: 500;
}

.al-immutable-banner__version {
  font-family: var(--pg-font-mono, monospace);
  font-size: 0.6875rem;
  color: rgba(255, 132, 128, 0.55);
  letter-spacing: 0.08em;
  text-transform: uppercase;
  white-space: nowrap;
  flex-shrink: 0;
}

/* ══════════════════════════════════════════════════════════
   PAGE HEADER
══════════════════════════════════════════════════════════ */
.al-page-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 1rem;
  margin-bottom: 1.5rem;
  padding-top: 2rem;
}

.al-page-title {
  font-family: var(--pg-font-display, 'Syne', sans-serif);
  font-size: 1.75rem;
  font-weight: 700;
  color: var(--pg-text, #e8f0eb);
  letter-spacing: -0.02em;
  line-height: 1.15;
}

.al-page-subtitle {
  font-size: 0.8125rem;
  color: var(--pg-text-faint, #4d6b57);
  margin-top: 0.25rem;
  font-family: var(--pg-font-mono, monospace);
  letter-spacing: 0.04em;
}

.al-page-header__actions {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  flex-wrap: wrap;
}

/* Badge niveau superadmin */
.al-level-badge {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 6px 14px;
  background: rgba(192, 132, 252, 0.10);
  border: 1px solid rgba(192, 132, 252, 0.25);
  border-radius: 9999px;
  font-size: 0.6875rem;
  font-weight: 700;
  letter-spacing: 0.07em;
  color: #c084fc;
  text-transform: uppercase;
}

/* ══════════════════════════════════════════════════════════
   BARRE DE FILTRES
══════════════════════════════════════════════════════════ */
.al-filters {
  display: flex;
  flex-wrap: wrap;
  gap: 0.625rem;
  margin-bottom: 1.5rem;
  align-items: center;
}

.al-filter-field {
  position: relative;
  display: flex;
  align-items: center;
  flex: 1;
  min-width: 140px;

  &.al-filter-field--lg    { min-width: 200px; flex: 2; }
  &.al-filter-field--date  { min-width: 150px; flex: 1.2; }
}

.al-filter-field__icon {
  position: absolute;
  left: 0.75rem;
  font-size: 16px;
  color: var(--pg-text-faint, #4d6b57);
  pointer-events: none;
  z-index: 1;
}

.al-filter-input {
  width: 100%;
  min-height: 40px;
  padding: 0 0.875rem 0 2.5rem;
  background: var(--pg-surface-3, #1c2b20);
  border: 1px solid var(--pg-border, rgba(47,232,162,0.08));
  border-radius: var(--pg-r-md, 10px);
  color: var(--pg-text, #e8f0eb);
  font-size: 0.875rem;
  font-family: var(--pg-font-body, 'DM Sans', sans-serif);
  outline: none;
  transition: border-color 0.18s ease, box-shadow 0.18s ease;

  &::placeholder { color: var(--pg-text-faint, #4d6b57); }
  &:focus {
    border-color: rgba(47, 232, 162, 0.35);
    box-shadow: 0 0 0 3px rgba(47, 232, 162, 0.08);
  }
}

.al-btn--dim { opacity: 0.4; }

/* ══════════════════════════════════════════════════════════
   LAYOUT PRINCIPAL split 60/40
══════════════════════════════════════════════════════════ */
.al-layout {
  display: grid;
  grid-template-columns: 1fr;
  gap: 1.25rem;
  align-items: start;

  &.al-layout--panel-open {
    grid-template-columns: 1fr 400px;
  }
}

/* ══════════════════════════════════════════════════════════
   COLONNE TABLE — HEADER
══════════════════════════════════════════════════════════ */
.al-table-col { min-width: 0; }

.al-table-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 0.75rem;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.al-table-header__left {
  display: flex;
  align-items: center;
  gap: 0.875rem;
}

.al-table-header__title {
  font-family: var(--pg-font-display, 'Syne', sans-serif);
  font-size: 1.125rem;
  font-weight: 700;
  color: var(--pg-text, #e8f0eb);
}

.al-entries-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 12px;
  background: var(--pg-surface-3, #1c2b20);
  border: 1px solid var(--pg-border, rgba(47,232,162,0.08));
  border-radius: 9999px;
  font-size: 0.6875rem;
  font-weight: 700;
  color: var(--pg-text-muted, #8aab96);
  letter-spacing: 0.05em;
  min-width: 110px;
  justify-content: center;
}

.al-active-filter-pill {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 10px;
  background: rgba(245, 166, 35, 0.10);
  border: 1px solid rgba(245, 166, 35, 0.22);
  border-radius: 9999px;
  font-size: 0.6875rem;
  font-weight: 700;
  color: var(--pg-amber, #f5a623);
  text-transform: uppercase;
  letter-spacing: 0.05em;

  .material-symbols-outlined { font-size: 14px; }
}

/* ══════════════════════════════════════════════════════════
   SKELETON LOADER
══════════════════════════════════════════════════════════ */
.al-skeleton-wrapper {
  background: var(--pg-surface-1, #111317);
  border: 1px solid var(--pg-border, rgba(47,232,162,0.08));
  border-radius: 14px;
  overflow: hidden;
  padding: 0.5rem 0;
}

.al-skeleton-row {
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 0.875rem 1rem;
  border-bottom: 1px solid rgba(47, 232, 162, 0.03);

  &:last-child { border-bottom: none; }
}

.al-skel {
  background: linear-gradient(
    90deg,
    var(--pg-surface-2, #152118) 0%,
    var(--pg-surface-3, #1c2b20) 50%,
    var(--pg-surface-2, #152118) 100%
  );
  background-size: 200% 100%;
  border-radius: 6px;
  animation: pg-shimmer 1.8s ease-in-out infinite;

  &.al-skel--avatar  { width: 36px; height: 36px; border-radius: 50%; flex-shrink: 0; }
  &.al-skel--name    { height: 14px; width: 110px; }
  &.al-skel--badge   { height: 22px; width: 90px; border-radius: 9999px; }
  &.al-skel--text    { height: 12px; flex: 1; }
  &.al-skel--short   { flex: 0.6; }
}

/* ══════════════════════════════════════════════════════════
   TABLE
══════════════════════════════════════════════════════════ */
.al-table-wrapper { border-radius: 14px; overflow: hidden; }

.al-table { font-size: 0.875rem; }

/* En-têtes avec tri */
.al-th {
  position: relative;
  user-select: none;
  white-space: nowrap;
  padding: 0.875rem 1rem;

  &.al-th--sortable {
    cursor: pointer;

    &:hover { color: var(--pg-text, #e8f0eb); }
  }

  &.al-th--sorted { color: var(--pg-green, #2fe8a2); }
}

.al-sort-icon {
  font-size: 14px;
  margin-left: 4px;
  vertical-align: middle;
  opacity: 0.5;
  transition: opacity 0.15s ease;
}
.al-th--sorted .al-sort-icon { opacity: 1; color: var(--pg-green, #2fe8a2); }

/* Lignes */
.al-tr {
  cursor: pointer;
  transition: background 0.15s ease;

  &.al-tr--selected {
    background: rgba(47, 232, 162, 0.06) !important;
    border-left: 2px solid var(--pg-green, #2fe8a2);

    td:first-child { padding-left: calc(1rem - 2px); }
  }

  /* Lignes critiques (AUTH_FAIL, DELETE) — teinte rouge subtile */
  &.al-tr--critical {
    &:hover { background: rgba(255, 132, 128, 0.04) !important; }
  }

  &:focus { outline: 2px solid var(--pg-green, #2fe8a2); outline-offset: -2px; }
}

.al-td {
  padding: 0.875rem 1rem;
  vertical-align: middle;

  &.al-td--user   { min-width: 160px; }
  &.al-td--module { min-width: 110px; }
  &.al-td--date   { min-width: 130px; white-space: nowrap; }
  &.al-td--ip     { min-width: 100px; }

  &.al-td--empty {
    padding: 0;
    border: none;
  }
}

/* Cellule utilisateur */
.al-user-cell {
  display: flex;
  align-items: center;
  gap: 0.625rem;
}

.al-avatar {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: var(--pg-font-display, 'Syne', sans-serif);
  font-size: 0.6875rem;
  font-weight: 700;
  flex-shrink: 0;
  border: 1.5px solid;

  &:is(.al-avatar--patient)    { background: rgba(74,106,249,0.12); border-color: rgba(74,106,249,0.25); color: #7eb8ff; }
  &:is(.al-avatar--pharmacien) { background: rgba(47,232,162,0.10); border-color: rgba(47,232,162,0.22); color: #2fe8a2; }
  &:is(.al-avatar--admin)      { background: rgba(245,166,35,0.10); border-color: rgba(245,166,35,0.22); color: #f5a623; }
  &:is(.al-avatar--super_admin){ background: rgba(192,132,252,0.10);border-color: rgba(192,132,252,0.22);color: #c084fc; }
  &:is(.al-avatar--default)    { background: var(--pg-surface-3,#1c2b20); border-color: var(--pg-border,rgba(47,232,162,0.08)); color: var(--pg-text-muted,#8aab96); }
}

.al-user-info {
  display: flex;
  flex-direction: column;
  gap: 1px;
  min-width: 0;
}

.al-user-name {
  font-weight: 600;
  font-size: 0.875rem;
  color: var(--pg-text, #e8f0eb);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 120px;
}

.al-user-role {
  font-size: 0.6875rem;
  color: var(--pg-text-faint, #4d6b57);
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

/* Badge action coloré */
.al-action-badge {
  display: inline-flex;
  align-items: center;
  padding: 4px 9px;
  border-radius: 6px;
  font-size: 0.6875rem;
  font-weight: 700;
  letter-spacing: 0.04em;
  font-family: var(--pg-font-mono, monospace);
  border: 1px solid transparent;
  white-space: nowrap;

  /* CREATE — vert */
  &:is(.al-action-badge--CREATE)   { background: rgba(47,232,162,0.10); color: #2fe8a2;  border-color: rgba(47,232,162,0.22); }
  /* UPDATE — orange ambre */
  &:is(.al-action-badge--UPDATE)   { background: rgba(245,166,35,0.10); color: #f5a623;  border-color: rgba(245,166,35,0.22); }
  /* DELETE — rouge */
  &:is(.al-action-badge--DELETE)   { background: rgba(255,132,128,0.12); color: #ff8480; border-color: rgba(255,132,128,0.25); }
  /* LOGIN — bleu */
  &:is(.al-action-badge--LOGIN)    { background: rgba(74,106,249,0.10); color: #7eb8ff;  border-color: rgba(74,106,249,0.22); }
  /* LOGOUT — gris bleuté */
  &:is(.al-action-badge--LOGOUT)   { background: rgba(126,184,255,0.08); color: #7eb8ff; border-color: rgba(126,184,255,0.15); }
  /* AUTH_FAIL — rouge vif + pulsation */
  &:is(.al-action-badge--AUTH_FAIL){
    background: rgba(255,80,80,0.15);
    color: #ff6b6b;
    border-color: rgba(255,80,80,0.30);
    animation: al-pulse-danger 2s ease-in-out infinite;
  }
  /* EXPORT — bleu clair */
  &:is(.al-action-badge--EXPORT)   { background: rgba(74,106,249,0.12); color: #7eb8ff;  border-color: rgba(74,106,249,0.20); }
  /* ARCHIVE — violet */
  &:is(.al-action-badge--ARCHIVE)  { background: rgba(192,132,252,0.10); color: #c084fc; border-color: rgba(192,132,252,0.22); }
  /* SECURITY — rouge + icône alerte */
  &:is(.al-action-badge--SECURITY) { background: rgba(255,50,50,0.18); color: #ff6b6b;   border-color: rgba(255,50,50,0.30); }
  /* OTHER — muted */
  &:is(.al-action-badge--OTHER)    { background: var(--pg-surface-3,#1c2b20); color: var(--pg-text-muted,#8aab96); border-color: var(--pg-border,rgba(47,232,162,0.08)); }
}

/* Chip module */
.al-module-chip {
  font-size: 0.8125rem;
  color: var(--pg-text-muted, #8aab96);
}

/* Date */
.al-date-cell {
  display: flex;
  flex-direction: column;
  gap: 1px;
}
.al-date-main {
  font-size: 0.8125rem;
  font-weight: 500;
  color: var(--pg-text, #e8f0eb);
}
.al-date-time {
  font-family: var(--pg-font-mono, monospace);
  font-size: 0.6875rem;
  color: var(--pg-text-faint, #4d6b57);
}

/* IP */
.al-ip-code {
  font-family: var(--pg-font-mono, monospace);
  font-size: 0.75rem;
  background: var(--pg-surface-3, #1c2b20);
  padding: 2px 7px;
  border-radius: 4px;
  color: var(--pg-text-muted, #8aab96);
  border: 1px solid var(--pg-border, rgba(47,232,162,0.08));
}

/* ══════════════════════════════════════════════════════════
   PAGINATION
══════════════════════════════════════════════════════════ */
.al-pagination {
  display: flex;
  align-items: center;
  gap: 0.375rem;
  padding: 1rem 0 0.25rem;
  flex-wrap: wrap;
}

.al-page-btn {
  min-width: 36px;
  height: 36px;
  padding: 0 0.5rem;
  border-radius: var(--pg-r-md, 10px);
  background: var(--pg-surface-3, #1c2b20);
  border: 1px solid var(--pg-border, rgba(47,232,162,0.08));
  color: var(--pg-text-muted, #8aab96);
  font-size: 0.8125rem;
  font-weight: 600;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  transition: all 0.15s ease;
  font-family: var(--pg-font-body, 'DM Sans', sans-serif);

  .material-symbols-outlined { font-size: 18px; }

  &:hover:not(:disabled) {
    background: var(--pg-surface-4, #243328);
    border-color: rgba(47,232,162,0.18);
    color: var(--pg-text, #e8f0eb);
  }

  &.al-page-btn--active {
    background: var(--pg-green, #2fe8a2);
    border-color: var(--pg-green, #2fe8a2);
    color: #07140e;
    font-weight: 700;
  }

  &:disabled {
    opacity: 0.3;
    cursor: not-allowed;
    pointer-events: none;
  }
}

.al-page-sep {
  color: var(--pg-text-faint, #4d6b57);
  padding: 0 0.25rem;
  font-size: 0.8125rem;
}

.al-page-info {
  margin-left: auto;
  font-size: 0.75rem;
  color: var(--pg-text-faint, #4d6b57);
  font-family: var(--pg-font-mono, monospace);
}

/* ══════════════════════════════════════════════════════════
   PANEL DÉTAIL (colonne droite)
══════════════════════════════════════════════════════════ */
.al-detail-panel {
  background: var(--pg-surface-1, #111317);
  border: 1px solid var(--pg-border, rgba(47,232,162,0.08));
  border-radius: 16px;
  overflow: hidden;
  position: sticky;
  top: 1.25rem;
  max-height: calc(100dvh - 2.5rem);
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  animation: pg-slide-up 0.22s cubic-bezier(0.4,0,0.2,1);

  &.al-detail-panel--placeholder {
    min-height: 400px;
    justify-content: center;
    align-items: center;
    border-style: dashed;
    border-color: var(--pg-border-muted, rgba(47,232,162,0.04));
    background: transparent;
  }
}

/* Header panel */
.al-detail-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 1.25rem 1.25rem 0.75rem;
  border-bottom: 1px solid var(--pg-border-muted, rgba(47,232,162,0.04));
}

.al-detail-header__right {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-shrink: 0;
}

.al-detail-title {
  font-family: var(--pg-font-display, 'Syne', sans-serif);
  font-size: 1rem;
  font-weight: 700;
  color: var(--pg-text, #e8f0eb);
  line-height: 1.25;
}

.al-trx-id {
  font-family: var(--pg-font-mono, monospace);
  font-size: 0.6875rem;
  color: var(--pg-green, #2fe8a2);
  background: rgba(47,232,162,0.08);
  padding: 3px 8px;
  border-radius: 5px;
  border: 1px solid rgba(47,232,162,0.15);
}

.al-panel-close {
  width: 28px;
  height: 28px;
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: none;
  border: none;
  color: var(--pg-text-faint, #4d6b57);
  cursor: pointer;
  transition: background 0.15s ease, color 0.15s ease;

  .material-symbols-outlined { font-size: 18px; }

  &:hover {
    background: var(--pg-surface-3, #1c2b20);
    color: var(--pg-text, #e8f0eb);
  }
}

/* Meta : Timestamp + Event Source */
.al-detail-meta {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.75rem;
  padding: 0.875rem 1.25rem;
}

.al-meta-item {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.al-meta-label {
  font-size: 0.625rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--pg-text-faint, #4d6b57);
}

.al-meta-value {
  font-family: var(--pg-font-mono, monospace);
  font-size: 0.75rem;
  color: var(--pg-text-muted, #8aab96);
  word-break: break-all;
}

/* Blocs diff */
.al-diff-block {
  margin: 0 1.25rem 1rem;
  border-radius: 10px;
  overflow: hidden;
  border: 1px solid transparent;

  &.al-diff-block--old {
    border-color: rgba(255, 132, 128, 0.18);
    background: rgba(255, 80, 80, 0.05);
  }

  &.al-diff-block--new {
    border-color: rgba(47, 232, 162, 0.18);
    background: rgba(47, 232, 162, 0.04);
  }

  &.al-diff-block--empty {
    opacity: 0.5;
  }
}

.al-diff-block__header {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 0.5rem 0.875rem;
  border-bottom: 1px solid rgba(255,255,255,0.04);
}

.al-diff-dot {
  font-size: 16px;

  &.al-diff-dot--old { color: var(--pg-error, #ff8480); }
  &.al-diff-dot--new { color: var(--pg-green, #2fe8a2); }
}

.al-diff-label {
  font-size: 0.625rem;
  font-weight: 700;
  letter-spacing: 0.09em;
  text-transform: uppercase;
  color: var(--pg-text-faint, #4d6b57);
}

.al-diff-code {
  margin: 0;
  padding: 0.75rem 0.875rem;
  font-family: var(--pg-font-mono, monospace);
  font-size: 0.75rem;
  line-height: 1.6;
  color: var(--pg-text-muted, #8aab96);
  white-space: pre-wrap;
  word-break: break-all;
  overflow-x: auto;

  code { background: none; padding: 0; color: inherit; font-family: inherit; border: none; }

  &.al-diff-code--new code { color: rgba(47, 232, 162, 0.85); }
  &.al-diff-code--old code { color: rgba(255, 132, 128, 0.75); }
}

.al-diff-none {
  padding: 0.75rem 0.875rem;
  font-size: 0.75rem;
  color: var(--pg-text-faint, #4d6b57);
  font-style: italic;
}

/* Sécurité */
.al-security-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.75rem;
  margin: 0 1.25rem 1.25rem;
}

.al-security-card {
  background: var(--pg-surface-2, #152118);
  border: 1px solid var(--pg-border, rgba(47,232,162,0.08));
  border-radius: 10px;
  padding: 0.875rem;
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.al-security-card__label {
  font-size: 0.5625rem;
  font-weight: 700;
  letter-spacing: 0.09em;
  text-transform: uppercase;
  color: var(--pg-text-faint, #4d6b57);
  margin-bottom: 2px;
}

.al-security-card__value {
  font-size: 0.75rem;
  font-weight: 600;
  display: flex;
  align-items: center;
  gap: 4px;

    &.al-security-card__value--green { color: var(--pg-green, #2fe8a2); }
    &.al-security-card__value--red   { color: var(--pg-error, #ff8480); }
}

.al-hash-code {
  font-family: var(--pg-font-mono, monospace);
  font-size: 0.6875rem;
  color: var(--pg-text-faint, #4d6b57);
  word-break: break-all;
  line-height: 1.5;
}

/* Bouton export PDF */
.al-export-btn {
  margin: 0 1.25rem 1.25rem;
  width: calc(100% - 2.5rem);
  height: 52px;
  font-size: 0.9375rem;
  font-family: var(--pg-font-body, 'DM Sans', sans-serif);
  font-weight: 600;
  border-radius: 12px;

  .material-symbols-outlined { font-size: 20px; }
}

/* Placeholder panel vide */
.al-panel-placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 0.875rem;
  padding: 3rem 1.5rem;
  text-align: center;
}

.al-panel-placeholder__icon {
  font-size: 36px;
  color: var(--pg-text-faint, #4d6b57);
  display: block;
  margin-bottom: 0.25rem;
}

.al-panel-placeholder__title {
  font-family: var(--pg-font-display, 'Syne', sans-serif);
  font-size: 1rem;
  font-weight: 600;
  color: var(--pg-text-muted, #8aab96);
}

.al-panel-placeholder__desc {
  font-size: 0.8125rem;
  color: var(--pg-text-faint, #4d6b57);
  line-height: 1.6;
  max-width: 240px;
}

/* ══════════════════════════════════════════════════════════
   RESPONSIVE
══════════════════════════════════════════════════════════ */
@media (max-width: 1200px) {
  .al-layout--panel-open {
    grid-template-columns: 1fr 360px;
  }
}

@media (max-width: 1024px) {
  .al-layout--panel-open {
    grid-template-columns: 1fr;
  }

  .al-detail-panel {
    position: fixed;
    inset: 0;
    top: auto;
    height: 85dvh;
    border-radius: 20px 20px 0 0;
    z-index: var(--z-modal, 500);
    max-height: 85dvh;
    box-shadow: 0 -16px 64px rgba(0,0,0,0.7);
  }

  .al-immutable-banner__version { display: none; }
}

@media (max-width: 640px) {
  .al-filters { gap: 0.5rem; }
  .al-filter-field { min-width: 100%; flex: none; }
  .al-security-row { grid-template-columns: 1fr; }
  .al-detail-meta { grid-template-columns: 1fr; }
  .al-page-info { display: none; }
  .al-level-badge { display: none; }
}

/* ══════════════════════════════════════════════════════════
   ANIMATIONS locales
══════════════════════════════════════════════════════════ */
@keyframes al-pulse-danger {
  0%, 100% { opacity: 1; }
  50%       { opacity: 0.6; }
}

@keyframes pg-shimmer {
  0%   { background-position: -200% 0; }
  100% { background-position:  200% 0; }
}

@keyframes pg-slide-up {
  from { opacity: 0; transform: translateY(10px); }
  to   { opacity: 1; transform: translateY(0); }
}

/* Scrollbar panel détail */
.al-detail-panel::-webkit-scrollbar       { width: 4px; }
.al-detail-panel::-webkit-scrollbar-track { background: transparent; }
.al-detail-panel::-webkit-scrollbar-thumb { background: var(--pg-surface-4, #243328); border-radius: 4px; }
  `],
})
export class AuditLogsComponent implements OnInit, OnDestroy {

  // ── DI ─────────────────────────────────────────────────────
  private readonly api    = inject(ApiService);
  private readonly toast  = inject(ToastService);
  private readonly cdr    = inject(ChangeDetectorRef);

  // ── Constantes exposées au template ────────────────────────
  readonly SYSTEM_VERSION = SYSTEM_VERSION;
  readonly skeletonRows   = Array.from({ length: 8 }, (_, i) => i);

  // ── Helpers exposés au template ────────────────────────────
  readonly getInitials      = getInitials;
  readonly maskIp           = maskIp;
  readonly getActionCategory = (action: string) =>
    getActionCategory(action) as string;

  // ── State (Signals) ────────────────────────────────────────
  logs        = signal<AuditLogEntry[]>([]);
  total       = signal(0);
  loading     = signal(true);
  exporting   = signal(false);
  page        = signal(1);
  selectedLog = signal<AuditLogEntry | null>(null);

  sort = signal<SortState>({ column: 'created_at', direction: 'desc' });

  // ── Filtres ────────────────────────────────────────────────
  filters: AuditFilters = {
    user:   '',
    action: '',
    module: '',
    from:   '',
    to:     '',
  };

  // ── Computed ───────────────────────────────────────────────
  totalPages = computed(() => Math.max(1, Math.ceil(this.total() / PER_PAGE)));

  hasActiveFilters = computed(() =>
    this.filters.user   !== '' ||
    this.filters.action !== '' ||
    this.filters.module !== '' ||
    this.filters.from   !== '' ||
    this.filters.to     !== ''
  );

  /** Fenêtre glissante de pagination : max 7 boutons + ellipses */
  visiblePages = computed<number[]>(() => {
    const total = this.totalPages();
    const cur   = this.page();
    if (total <= 7) return Array.from({ length: total }, (_, i) => i + 1);

    const pages: number[] = [1];
    if (cur > 3)           pages.push(-1);            // ellipse gauche
    const start = Math.max(2, cur - 1);
    const end   = Math.min(total - 1, cur + 1);
    for (let i = start; i <= end; i++) pages.push(i);
    if (cur < total - 2)   pages.push(-1);            // ellipse droite
    pages.push(total);
    return pages;
  });

  // ── Cleanup ────────────────────────────────────────────────
  private readonly destroy$ = new Subject<void>();

  // ── Lifecycle ──────────────────────────────────────────────
  ngOnInit(): void {
    this.load();
  }

  ngOnDestroy(): void {
    this.destroy$.next();
    this.destroy$.complete();
  }

  // ── Chargement ─────────────────────────────────────────────
  load(): void {
    this.loading.set(true);

    const params: Record<string, string | number> = {
      page:  this.page(),
      limit: PER_PAGE,
    };

    // Envoi uniquement des filtres non vides
    if (this.filters.user.trim())
      params['user']   = this.filters.user.trim();
    if (this.filters.action.trim())
      params['action'] = this.filters.action.trim().toUpperCase();
    if (this.filters.module.trim())
      params['module'] = this.filters.module.trim();
    if (this.filters.from)
      params['from']   = this.filters.from;
    if (this.filters.to)
      params['to']     = this.filters.to;

    // Tri
    if (this.sort().column) {
      params['sort_by']  = this.sort().column as string;
      params['sort_dir'] = this.sort().direction;
    }

    this.api.get<{ logs: AuditLogEntry[]; total: number; page: number; pages: number }>(
      '/logs/audit', params
    ).pipe(takeUntil(this.destroy$)).subscribe({
      next: res => {
        if (res.success) {
          const data = res.data as AuditLogResponse;
          this.logs.set(data.logs  ?? []);
          this.total.set(data.total ?? 0);
          // Désélection si la ligne n'est plus dans la page
          const sel = this.selectedLog();
          if (sel && !data.logs.find(l => l.id === sel.id)) {
            this.selectedLog.set(null);
          }
        } else {
          this.toast.error(res.message ?? 'Erreur de chargement');
        }
        this.loading.set(false);
      },
      error: err => {
        this.loading.set(false);
        const msg = err?.error?.message ?? 'Erreur réseau — journal d\'audit inaccessible';
        this.toast.error(msg);
      },
    });
  }

  // ── Filtres ────────────────────────────────────────────────

  /** Déclenchement avec debounce sur saisie clavier */
  private filterChange$ = new Subject<void>();

  /** Appelé par ngModelChange sur chaque input */
  onFilterChange(): void {
    // Init lazy du Subject (évite le debounce au premier render)
    if (!this.filterChange$.observed) {
      this.filterChange$
        .pipe(
          debounceTime(DEBOUNCE_MS),
          distinctUntilChanged(),
          takeUntil(this.destroy$),
        )
        .subscribe(() => {
          this.page.set(1);
          this.load();
        });
    }
    this.filterChange$.next();
  }

  /** Applique immédiatement (bouton "Filtrer") */
  applyFilters(): void {
    this.page.set(1);
    this.load();
  }

  resetFilters(): void {
    this.filters = { user: '', action: '', module: '', from: '', to: '' };
    this.page.set(1);
    this.selectedLog.set(null);
    this.load();
  }

  // ── Pagination ─────────────────────────────────────────────
  changePage(p: number): void {
    if (p < 1 || p > this.totalPages()) return;
    this.page.set(p);
    this.load();
  }

  // ── Tri ────────────────────────────────────────────────────
  toggleSort(column: keyof AuditLogEntry): void {
    const cur = this.sort();
    if (cur.column === column) {
      this.sort.set({ column, direction: cur.direction === 'asc' ? 'desc' : 'asc' });
    } else {
      this.sort.set({ column, direction: 'desc' });
    }
    this.page.set(1);
    this.load();
  }

  sortIconFor(column: keyof AuditLogEntry): string {
    const s = this.sort();
    if (s.column !== column) return 'unfold_more';
    return s.direction === 'asc' ? 'keyboard_arrow_up' : 'keyboard_arrow_down';
  }

  // ── Sélection d'une ligne ──────────────────────────────────
  selectLog(log: AuditLogEntry): void {
    // Toggle : cliquer sur la même ligne ferme le panel
    if (this.selectedLog()?.id === log.id) {
      this.selectedLog.set(null);
    } else {
      this.selectedLog.set(log);
    }
  }

  closePanel(): void {
    this.selectedLog.set(null);
  }

  // ── Helpers d'affichage ────────────────────────────────────

  /** Retourne la classe CSS de l'avatar selon le rôle */
  getRoleClass(role: string): string {
    const r = (role ?? '').toLowerCase();
    if (r === 'super_admin')  return 'super_admin';
    if (r === 'admin')        return 'admin';
    if (r === 'pharmacien')   return 'pharmacien';
    if (r === 'patient')      return 'patient';
    return 'default';
  }

  /** Lignes critiques = DELETE ou AUTH_FAIL */
  isCritical(action: string): boolean {
    const cat = getActionCategory(action);
    return cat === 'DELETE' || cat === 'AUTH_FAIL' || cat === 'SECURITY';
  }

  /** Formate le hash SHA256 pour l'affichage (tronqué + '…') */
  formatHash(hash: string | null): string {
    if (!hash) return 'N/A';
    return `SHA256: ${hash.slice(0, 12)}…`;
  }

  // ── Export PDF ─────────────────────────────────────────────
  exportPdf(log: AuditLogEntry): void {
    this.exporting.set(true);

    this.api.get<{ url: string }>(
      `/logs/audit/${log.id}/export/pdf`
    ).pipe(takeUntil(this.destroy$)).subscribe({
      next: res => {
        this.exporting.set(false);
        if (res.success && res.data?.url) {
          // Ouvre le PDF dans un nouvel onglet
          window.open(res.data.url, '_blank', 'noopener,noreferrer');
          this.toast.success('Rapport PDF généré avec succès');
        } else {
          this.toast.error(res.message ?? 'Erreur lors de la génération du PDF');
        }
      },
      error: () => {
        this.exporting.set(false);
        this.toast.error('Impossible de générer le rapport PDF');
      },
    });
  }

  // ── Export CSV global ──────────────────────────────────────
  exportCsv(): void {
    this.exporting.set(true);

    const params: Record<string, string | number> = {};
    if (this.filters.user.trim())   params['user']   = this.filters.user.trim();
    if (this.filters.action.trim()) params['action'] = this.filters.action.trim().toUpperCase();
    if (this.filters.module.trim()) params['module'] = this.filters.module.trim();
    if (this.filters.from)          params['from']   = this.filters.from;
    if (this.filters.to)            params['to']     = this.filters.to;
    params['format'] = 'csv';
    params['limit']  = 10000; // export complet

    this.api.get<{ url: string }>('/logs/audit/export', params)
      .pipe(takeUntil(this.destroy$)).subscribe({
        next: res => {
          this.exporting.set(false);
          if (res.success && res.data?.url) {
            // Déclenche le téléchargement
            const a = document.createElement('a');
            a.href     = res.data.url;
            a.download = `audit_${new Date().toISOString().slice(0, 10)}.csv`;
            a.click();
            this.toast.success('Export CSV téléchargé');
          } else {
            // Fallback : génération côté client depuis les logs en mémoire
            this.exportCsvClientSide();
          }
        },
        error: () => {
          this.exporting.set(false);
          // Fallback : CSV client-side depuis les logs déjà chargés
          this.exportCsvClientSide();
        },
      });
  }

  /** Génération CSV côté client depuis les logs en mémoire (fallback) */
  private exportCsvClientSide(): void {
    const headers = ['ID', 'Date', 'Utilisateur', 'Email', 'Rôle', 'Action', 'Module', 'IP', 'Transaction ID'];
    const rows = this.logs().map(l => [
      l.id,
      l.created_at,
      l.user_name,
      l.user_email,
      l.user_role,
      l.action,
      l.module,
      l.ip_address ?? '',
      l.transaction_id ?? '',
    ]);

    const csvContent = [headers, ...rows]
      .map(row => row.map(cell => `"${String(cell).replace(/"/g, '""')}"`).join(','))
      .join('\n');

    const blob = new Blob(['\uFEFF' + csvContent], { type: 'text/csv;charset=utf-8;' });
    const url  = URL.createObjectURL(blob);
    const a    = document.createElement('a');
    a.href     = url;
    a.download = `audit_${new Date().toISOString().slice(0, 10)}.csv`;
    a.click();
    URL.revokeObjectURL(url);

    this.exporting.set(false);
    this.toast.success(`${this.logs().length} entrées exportées en CSV`);
  }
}
