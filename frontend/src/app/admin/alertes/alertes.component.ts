// Nathanael Ketsiam — PharmaGeo CM — alertes.component.ts
import { Component, OnInit, signal, inject } from '@angular/core';
import { NgFor, NgIf, DatePipe } from '@angular/common';
import { ApiService } from '../../core/services/api.service';
import { HeaderComponent } from '../../layout/header/header.component';
import { FooterComponent } from '../../layout/footer/footer.component';
import { SkeletonLoaderComponent } from '../../shared/components/skeleton-loader/skeleton-loader.component';
import { EmptyStateComponent } from '../../shared/components/empty-state/empty-state.component';

@Component({
  selector: 'app-alertes', standalone: true,
  imports: [NgFor, NgIf, DatePipe, HeaderComponent, FooterComponent, SkeletonLoaderComponent, EmptyStateComponent],
  template: `
    <app-header></app-header>
    <main class="page-container">
      <h1>🔔 Alertes Système</h1>
      <app-skeleton-loader *ngIf="loading()" variant="list" [count]="5"></app-skeleton-loader>
      <app-empty-state *ngIf="!loading() && alertes().length === 0" icon="🔔" title="Aucune alerte" message="Tout fonctionne normalement."></app-empty-state>
      <div class="alerts-list" *ngIf="!loading() && alertes().length > 0">
        <div *ngFor="let a of alertes()" class="alert-item" [class]="'alert-item--' + a.severity">
          <div class="alert-icon">{{ a.severity === 'critical' ? '🔴' : a.severity === 'warning' ? '⚠️' : 'ℹ️' }}</div>
          <div class="alert-content">
            <p class="alert-msg">{{ a.message }}</p>
            <span class="alert-date">{{ a.created_at | date:'dd/MM/yyyy HH:mm' }}</span>
          </div>
        </div>
      </div>
    </main>
    <app-footer></app-footer>
  `,
  styles: [`.page-container{max-width:900px;margin:0 auto;padding:1.5rem 1rem}h1{font-size:1.4rem;font-weight:700;margin:0 0 1.5rem}.alerts-list{display:flex;flex-direction:column;gap:.5rem}.alert-item{background:#fff;border-radius:10px;padding:1rem;display:flex;align-items:center;gap:1rem;box-shadow:0 1px 3px rgba(0,0,0,.06)}.alert-item--critical{border-left:4px solid #dc2626}.alert-item--warning{border-left:4px solid #d97706}.alert-item--info{border-left:4px solid #2563eb}.alert-icon{font-size:1.5rem}.alert-content{flex:1}.alert-msg{margin:0 0 .25rem;font-size:.95rem}.alert-date{color:#9ca3af;font-size:.8rem}`]
})
export class AlertesComponent implements OnInit {
  private api = inject(ApiService);
  alertes = signal<any[]>([]); loading = signal(true);
  ngOnInit(): void {
    this.api.get<any[]>('/admin/alertes').subscribe({
      next: res => { if (res.success) this.alertes.set(res.data); this.loading.set(false); },
      error: () => this.loading.set(false)
    });
  }
}
