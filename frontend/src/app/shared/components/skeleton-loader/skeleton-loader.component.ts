// Nathanael Ketsiam — PharmaGeo CM — skeleton-loader.component.ts
// REWRITE v5.1 : Clinical Vault dark mode
//   • Shimmer sur --pg-surface-container / --pg-surface-high (plus #f0f0f0 light)
//   • 3 variants : card, list, table
//   • Séparateurs via espace vertical, pas de border-bottom blanc
import { Component, Input } from '@angular/core';
import { NgSwitch, NgSwitchCase, NgSwitchDefault, NgFor } from '@angular/common';

@Component({
  selector: 'app-skeleton-loader',
  standalone: true,
  imports: [NgSwitch, NgSwitchCase, NgSwitchDefault, NgFor],
  template: `
    <ng-container [ngSwitch]="variant">

      <!-- ── CARD ── -->
      <div *ngSwitchCase="'card'" class="sk-card">
        <div *ngFor="let i of rows()" class="sk-card__item">
          <div class="sk sk-title"></div>
          <div class="sk sk-text"></div>
          <div class="sk sk-text sk-short"></div>
        </div>
      </div>

      <!-- ── LIST ── -->
      <div *ngSwitchCase="'list'" class="sk-list">
        <div *ngFor="let i of rows()" class="sk-list__row">
          <div class="sk sk-avatar"></div>
          <div class="sk-list__lines">
            <div class="sk sk-text"></div>
            <div class="sk sk-text sk-short"></div>
          </div>
        </div>
      </div>

      <!-- ── TABLE (default) ── -->
      <div *ngSwitchDefault class="sk-table">
        <!-- Header fantôme -->
        <div class="sk-table__head">
          <div class="sk sk-th sk-wide"></div>
          <div class="sk sk-th"></div>
          <div class="sk sk-th"></div>
          <div class="sk sk-th sk-short"></div>
        </div>
        <!-- Lignes -->
        <div *ngFor="let i of rows()" class="sk-table__row">
          <div class="sk-cell-group">
            <div class="sk sk-avatar sk-avatar--sm"></div>
            <div class="sk sk-cell-text sk-wide"></div>
          </div>
          <div class="sk sk-cell"></div>
          <div class="sk sk-cell"></div>
          <div class="sk sk-cell sk-short"></div>
        </div>
      </div>

    </ng-container>
  `,
  styles: [`
    /* ── Animation shimmer Clinical Vault ── */
    /* Utilise les CSS vars dark du design system au lieu de #f0f0f0 */
    .sk {
      background: linear-gradient(
        90deg,
        var(--pg-surface-container, #1e2023) 0%,
        var(--pg-surface-high, #282a2d)       40%,
        var(--pg-surface-container, #1e2023) 100%
      );
      background-size: 300% 100%;
      animation: sk-shimmer 1.6s ease-in-out infinite;
      border-radius: var(--pg-radius-sm, 0.25rem);
    }

    @keyframes sk-shimmer {
      0%   { background-position: 100% 0; }
      100% { background-position: -100% 0; }
    }

    /* ── Tailles ── */
    .sk-title  { height: 18px; width: 55%; }
    .sk-text   { height: 13px; width: 100%; }
    .sk-short  { width: 38%; }
    .sk-wide   { width: 35%; }
    .sk-th     { height: 11px; flex: 1; }
    .sk-cell   { height: 13px; flex: 1; }
    .sk-cell-text { height: 13px; }
    .sk-avatar {
      width: 38px; height: 38px;
      border-radius: 50%;
      flex-shrink: 0;
    }
    .sk-avatar--sm { width: 32px; height: 32px; }

    /* ── CARD variant ── */
    .sk-card { display: flex; flex-direction: column; gap: 1rem; }
    .sk-card__item {
      background: var(--pg-surface-container, #1e2023);
      border-radius: var(--pg-radius-lg, 0.75rem);
      padding: 1.25rem 1.5rem;
      display: flex;
      flex-direction: column;
      gap: 0.625rem;
    }

    /* ── LIST variant ── */
    .sk-list { display: flex; flex-direction: column; }
    .sk-list__row {
      display: flex;
      align-items: center;
      gap: 0.875rem;
      padding: 0.875rem 0;
    }
    .sk-list__lines { flex: 1; display: flex; flex-direction: column; gap: 0.5rem; }

    /* ── TABLE variant ── */
    .sk-table {
      background: var(--pg-surface-container, #1e2023);
      border-radius: var(--pg-radius-lg, 0.75rem);
      overflow: hidden;
    }

    .sk-table__head {
      display: flex;
      gap: 1rem;
      padding: 0.875rem 1rem;
      background: var(--pg-surface-lowest, #0c0e11);
      align-items: center;
    }

    .sk-table__row {
      display: flex;
      align-items: center;
      gap: 1rem;
      padding: 0.875rem 1rem;
    }

    /* Séparation tonale subtile entre lignes (pas de border blanc) */
    .sk-table__row:nth-child(even) {
      background: rgba(255, 255, 255, 0.012);
    }

    .sk-cell-group {
      display: flex;
      align-items: center;
      gap: 0.625rem;
      flex: 1.5;
      min-width: 0;
    }

    .sk-cell-text { flex: 1; }
  `]
})
export class SkeletonLoaderComponent {
  @Input() variant: 'card' | 'list' | 'table' = 'table';
  @Input() count = 5;
  rows() { return Array(this.count).fill(0); }
}
