// Nathanael Ketsiam — PharmaGeo CM — my-alerts.component.ts
import { Component, OnInit, signal, inject } from '@angular/core';
import { RouterLink } from '@angular/router';
import { NgFor, NgIf, DatePipe } from '@angular/common';
import { ApiService } from '../../core/services/api.service';
import { HeaderComponent } from '../../layout/header/header.component';
import { FooterComponent } from '../../layout/footer/footer.component';
import { SkeletonLoaderComponent } from '../../shared/components/skeleton-loader/skeleton-loader.component';
import { EmptyStateComponent } from '../../shared/components/empty-state/empty-state.component';

interface Alert { id: string; type: string; message: string; is_read: boolean; created_at: string; }

@Component({
  selector: 'app-my-alerts', standalone: true,
  imports: [ NgFor, NgIf, DatePipe, HeaderComponent, FooterComponent, SkeletonLoaderComponent, EmptyStateComponent],
  template: `
    <app-header></app-header>
    <main class="page-container">
      <h1>🔔 Mes Alertes</h1>
      <app-skeleton-loader *ngIf="loading()" variant="list" [count]="5"></app-skeleton-loader>
      <app-empty-state *ngIf="!loading() && alerts().length === 0" icon="🔔" title="Aucune alerte" message="Vous n'avez aucune alerte pour le moment."></app-empty-state>
      <div class="alerts-list" *ngIf="!loading() && alerts().length > 0">
        <div *ngFor="let a of alerts()" class="alert-item" [class.alert-item--unread]="!a.is_read">
          <div class="alert-icon">{{ a.type === 'rupture' ? '❌' : a.type === 'info' ? 'ℹ️' : '⚠️' }}</div>
          <div class="alert-content">
            <p class="alert-msg">{{ a.message }}</p>
            <span class="alert-date">{{ a.created_at | date:'dd/MM/yyyy HH:mm' }}</span>
          </div>
          <button *ngIf="!a.is_read" class="btn-read" (click)="markRead(a.id)">✓ Lu</button>
        </div>
      </div>
    </main>
    <app-footer></app-footer>
  `,
  styles: [`.page-container{max-width:800px;margin:0 auto;padding:1.5rem 1rem}h1{font-size:1.4rem;font-weight:700;margin:0 0 1.5rem}.alerts-list{display:flex;flex-direction:column;gap:.5rem}.alert-item{background:#fff;border-radius:10px;padding:1rem;display:flex;align-items:center;gap:1rem;box-shadow:0 1px 3px rgba(0,0,0,.06)}.alert-item--unread{border-left:4px solid #2563eb}.alert-icon{font-size:1.5rem}.alert-content{flex:1}.alert-msg{margin:0 0 .25rem;font-size:.95rem}.alert-date{color:#9ca3af;font-size:.8rem}.btn-read{background:#eff6ff;color:#2563eb;border:none;padding:.4rem .875rem;border-radius:6px;cursor:pointer;font-size:.85rem;font-weight:600;min-height:36px}`]
})
export class MyAlertsComponent implements OnInit {
  private api = inject(ApiService);
  alerts = signal<Alert[]>([]); loading = signal(true);
  ngOnInit(): void {
    this.api.get<Alert[]>('/pharmacien/alerts').subscribe({
      next: res => { if (res.success) this.alerts.set(res.data); this.loading.set(false); },
      error: () => this.loading.set(false)
    });
  }
  markRead(id: string): void {
    this.api.patch(`/pharmacien/alerts/${id}/read`, {}).subscribe({
      next: () => this.alerts.update(list => list.map(a => a.id === id ? { ...a, is_read: true } : a))
    });
  }
}
