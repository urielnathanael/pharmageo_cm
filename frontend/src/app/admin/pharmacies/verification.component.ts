// Nathanael Ketsiam — PharmaGeo CM — verification.component.ts
import { Component, OnInit, signal, inject } from '@angular/core';
import { NgFor, NgIf } from '@angular/common';
import { ApiService } from '../../core/services/api.service';
import { ToastService } from '../../core/services/toast.service';
import { HeaderComponent } from '../../layout/header/header.component';
import { FooterComponent } from '../../layout/footer/footer.component';
import { SkeletonLoaderComponent } from '../../shared/components/skeleton-loader/skeleton-loader.component';
import { EmptyStateComponent } from '../../shared/components/empty-state/empty-state.component';

@Component({
  selector: 'app-verification', standalone: true,
  imports: [NgFor, NgIf, HeaderComponent, FooterComponent, SkeletonLoaderComponent, EmptyStateComponent],
  template: `
    <app-header></app-header>
    <main class="page-container">
      <h1>✅ Vérification des Pharmacies</h1>
      <p class="subtitle">Pharmacies en attente de vérification de leur licence</p>
      <app-skeleton-loader *ngIf="loading()" variant="list" [count]="5"></app-skeleton-loader>
      <app-empty-state *ngIf="!loading() && pending().length === 0" icon="✅" title="Aucune vérification en attente" message="Toutes les pharmacies ont été traitées."></app-empty-state>
      <div class="verif-list" *ngIf="!loading() && pending().length > 0">
        <div *ngFor="let p of pending()" class="verif-card">
          <div class="verif-info">
            <h3>{{ p.name }}</h3>
            <p>{{ p.city }} | {{ p.phone }}</p>
            <a *ngIf="p.licence_url" [href]="p.licence_url" target="_blank" class="licence-link">📄 Voir la licence</a>
          </div>
          <div class="verif-actions">
            <button class="btn-verify" (click)="approve(p.id)">✅ Approuver</button>
            <button class="btn-reject" (click)="reject(p.id)">❌ Rejeter</button>
          </div>
        </div>
      </div>
    </main>
    <app-footer></app-footer>
  `,
  styles: [`
    .page-container{max-width:900px;margin:0 auto;padding:1.5rem 1rem}h1{font-size:1.4rem;font-weight:700;margin:0 0 .25rem}
    .subtitle{color:#6b7280;margin:0 0 1.5rem;font-size:.9rem}
    .verif-list{display:flex;flex-direction:column;gap:.75rem}
    .verif-card{background:#fff;border-radius:12px;padding:1.25rem;box-shadow:0 1px 4px rgba(0,0,0,.08);display:flex;align-items:center;justify-content:space-between;gap:1rem;flex-wrap:wrap}
    .verif-info h3{font-size:1rem;font-weight:700;margin:0 0 .25rem}
    .verif-info p{color:#6b7280;font-size:.875rem;margin:0}
    .licence-link{color:#2563eb;font-size:.875rem;text-decoration:none}
    .verif-actions{display:flex;gap:.5rem}
    .btn-verify,.btn-reject{min-height:48px;padding:0 1rem;border:none;border-radius:8px;font-size:.9rem;font-weight:600;cursor:pointer}
    .btn-verify{background:#dcfce7;color:#15803d}
    .btn-reject{background:#fee2e2;color:#b91c1c}
  `]
})
export class VerificationComponent implements OnInit {
  private api = inject(ApiService); private toast = inject(ToastService);
  pending = signal<any[]>([]); loading = signal(true);
  ngOnInit(): void {
    this.api.get<any[]>('/pharmacies/pending').subscribe({
      next: res => { if (res.success) this.pending.set(res.data); this.loading.set(false); },
      error: () => this.loading.set(false)
    });
  }
  approve(id: string): void {
    this.api.post(`/pharmacies/${id}/verify`, {}).subscribe({
      next: () => { this.toast.success('Pharmacie approuvée'); this.pending.update(l => l.filter(p => p.id !== id)); },
      error: err => this.toast.error(err.userMessage)
    });
  }
  reject(id: string): void {
    const reason = prompt('Motif du rejet :'); if (!reason) return;
    this.api.post(`/pharmacies/${id}/reject`, { reason }).subscribe({
      next: () => { this.toast.success('Pharmacie rejetée'); this.pending.update(l => l.filter(p => p.id !== id)); },
      error: err => this.toast.error(err.userMessage)
    });
  }
}
