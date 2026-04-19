// ============================================================
// PharmaGeo CM — Tableau de bord KYC (admin)
// Fichier    : frontend/src/app/admin/kyc/kyc-admin.component.ts
// Auteur     : Nathanael Ketsiam
// Version    : 1.0 | Avril 2026
// Description: Interface admin pour valider ou rejeter les dossiers KYC.
//              GET  /api/v1/kyc/pending  → liste en attente
//              POST /api/v1/kyc/{id}/valider  → valider
//              POST /api/v1/kyc/{id}/rejeter  → rejeter avec motif
// RÈGLE 3 : Admin ne voit JAMAIS les numéros de pièce (hashés côté backend)
// ============================================================

import { Component, OnInit, inject, signal } from '@angular/core';
import { NgIf, NgFor, DatePipe } from '@angular/common';
import { RouterLink } from '@angular/router';
import { ReactiveFormsModule, FormBuilder, Validators } from '@angular/forms';
import { ApiService } from '../../core/services/api.service';
import { ToastService } from '../../core/services/toast.service';

interface DossierKyc {
  id:           number;
  user_id:      number;
  user_email:   string;
  user_nom:     string;
  type_piece:   string;
  kyc_statut:   string;
  nom_piece:    string;
  prenom_piece: string;
  created_at:   string;
}

const TYPE_LABELS: Record<string, string> = {
  cni:       'CNI',
  passeport: 'Passeport',
  sejour:    'Titre de séjour',
};

@Component({
  selector: 'app-kyc-admin',
  standalone: true,
  imports: [NgIf, NgFor, RouterLink, DatePipe, ReactiveFormsModule],
  template: `
    <div class="pg-page">
      <!-- En-tête -->
      <div class="page-header">
        <div>
          <h1>Validation KYC</h1>
          <p class="sub">Examinez et validez les pièces d'identité des patients.</p>
        </div>
        <div class="header-actions">
          <span class="total-badge">{{ total() }} en attente</span>
          <a routerLink="/admin/dashboard" class="btn-back">← Dashboard</a>
        </div>
      </div>

      <!-- Règle rappel -->
      <div class="rule-banner">
        🔒 Règle : Les numéros de pièce d'identité ne sont jamais affichés
        (hashés côté serveur). Seul le Super Admin peut accéder aux données
        nominatives sur réquisition judiciaire.
      </div>

      <!-- Loading -->
      <div *ngIf="loading()" class="loading-state">
        <div class="spinner"></div>
        Chargement des dossiers…
      </div>

      <!-- Liste vide -->
      <div *ngIf="!loading() && dossiers().length === 0" class="empty-state">
        <span class="empty-icon">✓</span>
        <p>Aucun dossier KYC en attente de validation.</p>
      </div>

      <!-- Tableau -->
      <div *ngIf="!loading() && dossiers().length > 0" class="table-card">
        <table class="data-table">
          <thead>
            <tr>
              <th>#</th>
              <th>Utilisateur</th>
              <th>Nom sur pièce</th>
              <th>Type de pièce</th>
              <th>Soumis le</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr *ngFor="let d of dossiers()">
              <td class="mono text-muted">{{ d.id }}</td>
              <td>
                <span class="user-email">{{ d.user_email }}</span>
              </td>
              <td>{{ d.nom_piece }} {{ d.prenom_piece }}</td>
              <td>
                <span class="type-badge">{{ getTypeLabel(d.type_piece) }}</span>
              </td>
              <td class="mono">{{ d.created_at | date:'dd/MM/yy HH:mm' }}</td>
              <td class="actions-cell">
                <button class="btn-valider" (click)="valider(d)" [disabled]="actionLoading() === d.id">
                  {{ actionLoading() === d.id ? '…' : '✓ Valider' }}
                </button>
                <button class="btn-rejeter" (click)="ouvrirRejet(d)">
                  ✕ Rejeter
                </button>
              </td>
            </tr>
          </tbody>
        </table>

        <!-- Pagination -->
        <div *ngIf="totalPages() > 1" class="pagination">
          <button (click)="loadPage(currentPage() - 1)" [disabled]="currentPage() === 1" class="pg-btn">‹</button>
          <span class="pg-info">{{ currentPage() }} / {{ totalPages() }}</span>
          <button (click)="loadPage(currentPage() + 1)" [disabled]="currentPage() === totalPages()" class="pg-btn">›</button>
        </div>
      </div>

      <!-- Modal rejet -->
      <div *ngIf="rejetDossier()" class="modal-overlay" (click)="fermerRejet()">
        <div class="modal-box" (click)="$event.stopPropagation()">
          <h3>Rejeter le dossier de {{ rejetDossier()!.user_email }}</h3>
          <p class="modal-sub">
            Saisissez un motif explicite. L'utilisateur pourra resoumettre
            un nouveau document.
          </p>
          <form [formGroup]="rejetForm" (ngSubmit)="confirmerRejet()">
            <div class="fg">
              <label>Motif de rejet *</label>
              <textarea
                formControlName="motif"
                rows="3"
                placeholder="ex. Document illisible. Veuillez resoumettre une photo plus nette."
              ></textarea>
              <span class="hint-text">Minimum 10 caractères.</span>
            </div>
            <div class="modal-actions">
              <button type="button" class="btn-cancel" (click)="fermerRejet()">Annuler</button>
              <button type="submit" class="btn-rejeter-confirm"
                      [disabled]="rejetForm.invalid || actionLoading() !== null">
                {{ actionLoading() !== null ? 'Rejet en cours…' : 'Confirmer le rejet' }}
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  `,
  styles: [`
    .pg-page { max-width: 1100px; margin: 0 auto; padding: 1.5rem; font-family: 'Inter', sans-serif; }
    .page-header { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 1rem; flex-wrap: wrap; gap: 1rem; }
    h1 { font-size: 1.4rem; font-weight: 700; color: #1e3a5f; margin: 0; }
    .sub { color: #64748b; font-size: 0.875rem; margin: 0.25rem 0 0; }
    .header-actions { display: flex; align-items: center; gap: 0.75rem; }
    .total-badge { background: #fee2e2; color: #dc2626; font-size: 0.8rem; font-weight: 700; padding: 0.3rem 0.75rem; border-radius: 999px; }
    .btn-back { color: #2563eb; font-size: 0.875rem; text-decoration: none; }

    .rule-banner {
      background: #fffbeb; border: 1px solid #fde68a; border-radius: 8px;
      padding: 0.75rem 1rem; font-size: 0.8rem; color: #92400e;
      margin-bottom: 1.25rem; line-height: 1.6;
    }

    .table-card { background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 1.25rem; }
    .data-table { width: 100%; border-collapse: collapse; font-size: 0.875rem; }
    .data-table th { background: #f8fafc; padding: 0.65rem 1rem; text-align: left; font-weight: 600; color: #475569; border-bottom: 2px solid #e2e8f0; white-space: nowrap; }
    .data-table td { padding: 0.7rem 1rem; border-bottom: 1px solid #f1f5f9; vertical-align: middle; }
    .data-table tr:hover td { background: #f8fafc; }
    .mono { font-family: 'Courier New', monospace; font-size: 0.8rem; }
    .text-muted { color: #94a3b8; }
    .user-email { font-weight: 600; color: #1e3a5f; }
    .type-badge { background: #e0f2fe; color: #0284c7; font-size: 0.75rem; font-weight: 700; padding: 0.2rem 0.5rem; border-radius: 4px; }
    .actions-cell { display: flex; gap: 0.5rem; }
    .btn-valider { padding: 0.35rem 0.875rem; background: #16a34a; color: #fff; border: none; border-radius: 6px; font-size: 0.8rem; font-weight: 700; cursor: pointer; }
    .btn-valider:disabled { opacity: 0.5; cursor: not-allowed; }
    .btn-rejeter { padding: 0.35rem 0.875rem; background: #fff; color: #dc2626; border: 1px solid #fca5a5; border-radius: 6px; font-size: 0.8rem; font-weight: 700; cursor: pointer; }

    .loading-state { display: flex; align-items: center; gap: 0.75rem; padding: 2rem; color: #64748b; }
    .empty-state { text-align: center; padding: 3rem; color: #64748b; }
    .empty-icon { font-size: 2.5rem; display: block; margin-bottom: 0.75rem; }
    .spinner { width: 28px; height: 28px; border: 3px solid #e2e8f0; border-top-color: #1e3a5f; border-radius: 50%; animation: spin 0.8s linear infinite; }
    @keyframes spin { to { transform: rotate(360deg); } }

    .pagination { display: flex; align-items: center; justify-content: center; gap: 0.75rem; margin-top: 1rem; }
    .pg-btn { padding: 0.35rem 0.75rem; border: 1px solid #d1d5db; border-radius: 6px; background: #fff; cursor: pointer; }
    .pg-btn:disabled { opacity: 0.4; }
    .pg-info { font-size: 0.875rem; color: #64748b; }

    /* Modal */
    .modal-overlay { position: fixed; inset: 0; background: rgba(0,0,0,.45); z-index: 100; display: flex; align-items: center; justify-content: center; }
    .modal-box { background: #fff; border-radius: 12px; padding: 1.5rem; width: 90%; max-width: 480px; }
    h3 { font-size: 1rem; font-weight: 700; color: #1e3a5f; margin: 0 0 0.5rem; }
    .modal-sub { font-size: 0.875rem; color: #64748b; margin: 0 0 1rem; }
    .fg { display: flex; flex-direction: column; gap: 0.35rem; margin-bottom: 1rem; }
    .fg label { font-size: 0.8rem; font-weight: 600; color: #475569; text-transform: uppercase; }
    .fg textarea { padding: 0.75rem; border: 1px solid #d1d5db; border-radius: 8px; font-size: 0.875rem; outline: none; resize: vertical; font-family: 'Inter', sans-serif; }
    .hint-text { font-size: 0.75rem; color: #94a3b8; }
    .modal-actions { display: flex; gap: 0.75rem; justify-content: flex-end; }
    .btn-cancel { padding: 0.5rem 1rem; background: #f1f5f9; color: #475569; border: 1px solid #d1d5db; border-radius: 8px; cursor: pointer; font-size: 0.875rem; }
    .btn-rejeter-confirm { padding: 0.5rem 1.25rem; background: #dc2626; color: #fff; border: none; border-radius: 8px; cursor: pointer; font-size: 0.875rem; font-weight: 700; }
    .btn-rejeter-confirm:disabled { opacity: 0.5; cursor: not-allowed; }
  `]
})
export class KycAdminComponent implements OnInit {
  private api   = inject(ApiService);
  private toast = inject(ToastService);
  private fb    = inject(FormBuilder);

  dossiers     = signal<DossierKyc[]>([]);
  loading      = signal(true);
  actionLoading= signal<number | null>(null);
  total        = signal(0);
  currentPage  = signal(1);
  totalPages   = signal(1);
  rejetDossier = signal<DossierKyc | null>(null);

  rejetForm = this.fb.group({
    motif: ['', [Validators.required, Validators.minLength(10)]]
  });

  ngOnInit(): void { this.loadPage(1); }

  loadPage(page: number): void {
    this.loading.set(true);
    this.api.get<any>('/kyc/pending', { page, limit: 20 }).subscribe({
      next: res => {
        if (res.success) {
          this.dossiers.set(res.data.dossiers || []);
          this.total.set(res.data.total || 0);
          this.currentPage.set(page);
          this.totalPages.set(Math.ceil((res.data.total || 0) / 20));
        }
        this.loading.set(false);
      },
      error: () => this.loading.set(false)
    });
  }

  getTypeLabel(type: string): string { return TYPE_LABELS[type] ?? type; }

  valider(d: DossierKyc): void {
    this.actionLoading.set(d.id);
    this.api.post<any>(`/kyc/${d.id}/valider`, {}).subscribe({
      next: res => {
        this.toast.success(`KYC de ${d.user_email} validé.`);
        this.dossiers.update(list => list.filter(x => x.id !== d.id));
        this.total.update(n => n - 1);
        this.actionLoading.set(null);
      },
      error: err => {
        this.toast.error(err.userMessage || 'Erreur lors de la validation.');
        this.actionLoading.set(null);
      }
    });
  }

  ouvrirRejet(d: DossierKyc): void {
    this.rejetDossier.set(d);
    this.rejetForm.reset();
  }

  fermerRejet(): void { this.rejetDossier.set(null); }

  confirmerRejet(): void {
    if (this.rejetForm.invalid || !this.rejetDossier()) return;
    const d = this.rejetDossier()!;
    this.actionLoading.set(d.id);

    this.api.post<any>(`/kyc/${d.id}/rejeter`, { motif: this.rejetForm.value.motif }).subscribe({
      next: () => {
        this.toast.success(`Dossier de ${d.user_email} rejeté.`);
        this.dossiers.update(list => list.filter(x => x.id !== d.id));
        this.total.update(n => n - 1);
        this.actionLoading.set(null);
        this.fermerRejet();
      },
      error: err => {
        this.toast.error(err.userMessage || 'Erreur lors du rejet.');
        this.actionLoading.set(null);
      }
    });
  }
}
