// Nathanael Ketsiam — PharmaGeo CM — pharmacies-admin.component.ts
// FIX v5.1 :
//   • GET /pharmacies/admin/list  (était: /pharmacies — route publique sans auth)
//   • Extraire res.data.pharmacies  (le backend retourne {pharmacies:[], total, page, pages})
//   • is_verified → verification_status === 'verified'  (champ réel du backend)
import { Component, OnInit, signal, inject } from '@angular/core';
import { RouterLink } from '@angular/router';
import { NgFor, NgIf, NgClass } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ApiService } from '../../core/services/api.service';
import { ToastService } from '../../core/services/toast.service';
import { SkeletonLoaderComponent } from '../../shared/components/skeleton-loader/skeleton-loader.component';
import { EmptyStateComponent } from '../../shared/components/empty-state/empty-state.component';
import { HeaderComponent } from '../../layout/header/header.component';
import { FooterComponent } from '../../layout/footer/footer.component';

/** Shape retournée par PharmacyResponse.from_pharmacy() côté backend */
interface PharmacyAdmin {
  id: number;
  name: string;
  address?: string;
  latitude: number;
  longitude: number;
  phone?: string;
  whatsapp_number?: string;
  owner_user_id?: number;
  is_active: boolean;
  verification_status: 'pending' | 'verified' | 'rejected';
  verified_at?: string;
  reliability_score: number;
  report_count: number;
  created_at: string;
}

@Component({
  selector: 'app-pharmacies-admin',
  standalone: true,
  imports: [RouterLink, NgFor, NgIf, NgClass, FormsModule,
    SkeletonLoaderComponent, EmptyStateComponent, HeaderComponent, FooterComponent],
  template: `
    <app-header></app-header>
    <main class="page-container">

      <div class="page-header">
        <div>
          <h1>🏥 Gestion des Pharmacies</h1>
          <p class="page-subtitle">{{ total() }} pharmacie(s) au total</p>
        </div>
        <div class="page-actions">
          <a routerLink="/admin/verifications" class="btn btn-primary">✅ Vérifications en attente</a>
        </div>
      </div>

      <!-- Filtres -->
      <div class="filters-bar">
        <select class="filter-input" [(ngModel)]="statusFilter" (change)="load()">
          <option value="">Tous les statuts</option>
          <option value="pending">En attente</option>
          <option value="verified">Vérifiées</option>
          <option value="rejected">Rejetées</option>
        </select>
        <button class="btn btn-ghost" (click)="resetFilters()">🔄 Réinitialiser</button>
      </div>

      <app-skeleton-loader *ngIf="loading()" variant="table" [count]="8"></app-skeleton-loader>

      <app-empty-state
        *ngIf="!loading() && pharmacies().length === 0"
        icon="🏥" title="Aucune pharmacie"
        message="Aucune pharmacie ne correspond à vos critères.">
      </app-empty-state>

      <div class="table-wrapper" *ngIf="!loading() && pharmacies().length > 0">
        <table class="data-table">
          <thead>
            <tr>
              <th>Nom</th>
              <th class="hide-mobile">Adresse</th>
              <th class="hide-mobile">Téléphone</th>
              <th>Statut vérif.</th>
              <th>Actif</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr *ngFor="let p of pharmacies()">
              <td><strong>{{ p.name }}</strong></td>
              <td class="hide-mobile">{{ p.address ?? '—' }}</td>
              <td class="hide-mobile">{{ p.phone ?? '—' }}</td>
              <td>
                <span class="badge" [ngClass]="statusClass(p.verification_status)">
                  {{ statusLabel(p.verification_status) }}
                </span>
              </td>
              <td>
                <span class="badge" [ngClass]="p.is_active ? 'badge--green' : 'badge--red'">
                  {{ p.is_active ? 'Actif' : 'Inactif' }}
                </span>
              </td>
              <td>
                <button
                  *ngIf="p.verification_status === 'pending'"
                  class="btn btn-success btn-sm"
                  (click)="verify(p.id)">
                  Vérifier
                </button>
                <button
                  *ngIf="p.is_active"
                  class="btn btn-danger btn-sm"
                  (click)="deactivate(p.id)">
                  Désactiver
                </button>
              </td>
            </tr>
          </tbody>
        </table>

        <!-- Pagination -->
        <div class="pagination" *ngIf="totalPages() > 1">
          <button class="btn-page" [disabled]="page() === 1" (click)="changePage(page()-1)">◀</button>
          <button
            *ngFor="let p of pages()"
            class="btn-page" [class.active]="p === page()"
            (click)="changePage(p)">{{ p }}</button>
          <button class="btn-page" [disabled]="page() === totalPages()" (click)="changePage(page()+1)">▶</button>
        </div>
      </div>

    </main>
    <app-footer></app-footer>
  `,
  styleUrls: ['../users/users-list.component.scss']
})
export class PharmaciesAdminComponent implements OnInit {
  private api   = inject(ApiService);
  private toast = inject(ToastService);

  pharmacies   = signal<PharmacyAdmin[]>([]);
  total        = signal(0);
  loading      = signal(true);
  page         = signal(1);
  statusFilter = '';
  private readonly perPage = 20;

  totalPages() { return Math.ceil(this.total() / this.perPage); }
  pages()      { return Array.from({ length: this.totalPages() }, (_, i) => i + 1); }
  changePage(p: number) { this.page.set(p); this.load(); }

  ngOnInit(): void { this.load(); }

  load(): void {
    this.loading.set(true);
    const params: Record<string, string | number | boolean> = {
      page: this.page(),
      limit: this.perPage,
    };
    if (this.statusFilter) params['status_filter'] = this.statusFilter;

    // ✅ Appel correct : /pharmacies/admin/list (authentifié admin)
    this.api.get<any>('/pharmacies/admin/list', params).subscribe({
      next: res => {
        if (res.success) {
          const data = res.data as any;
          this.pharmacies.set(data.pharmacies ?? []);
          this.total.set(data.total ?? 0);
        }
        this.loading.set(false);
      },
      error: () => { this.loading.set(false); this.toast.error('Erreur de chargement'); }
    });
  }

  resetFilters(): void { this.statusFilter = ''; this.page.set(1); this.load(); }

  statusLabel(s: string): string {
    return { pending: '⏳ En attente', verified: '✅ Vérifiée', rejected: '❌ Rejetée' }[s] ?? s;
  }

  statusClass(s: string): string {
    return { pending: 'badge--orange', verified: 'badge--green', rejected: 'badge--red' }[s] ?? 'badge--gray';
  }

  verify(id: number): void {
    this.api.post(`/pharmacies/${id}/verify`, {}).subscribe({
      next: () => {
        this.toast.success('Pharmacie vérifiée');
        this.pharmacies.update(l => l.map(p =>
          p.id === id ? { ...p, verification_status: 'verified' as const } : p
        ));
      },
      error: err => this.toast.error(err?.error?.detail ?? 'Erreur lors de la vérification')
    });
  }

  deactivate(id: number): void {
    this.api.post(`/pharmacies/${id}/deactivate`, {}).subscribe({
      next: () => {
        this.toast.success('Pharmacie désactivée');
        this.pharmacies.update(l => l.map(p =>
          p.id === id ? { ...p, is_active: false } : p
        ));
      },
      error: err => this.toast.error(err?.error?.detail ?? 'Erreur lors de la désactivation')
    });
  }
}
