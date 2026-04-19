// Nathanael Ketsiam — PharmaGeo CM — my-activity.component.ts
import { Component, OnInit, signal, inject } from '@angular/core';
import { RouterLink } from '@angular/router';
import { NgFor, NgIf, NgClass, DatePipe } from '@angular/common';
import { ApiService } from '../../core/services/api.service';
import { ConnectionLog } from '../../core/models/user.model';
import { HeaderComponent } from '../../layout/header/header.component';
import { FooterComponent } from '../../layout/footer/footer.component';
import { SkeletonLoaderComponent } from '../../shared/components/skeleton-loader/skeleton-loader.component';

@Component({
  selector: 'app-my-activity',
  standalone: true,
  imports: [RouterLink, NgFor, NgIf, NgClass, DatePipe, HeaderComponent, FooterComponent, SkeletonLoaderComponent],
  template: `
    <app-header></app-header>
    <main class="activity-container">
      <div class="page-header">
        <a routerLink="/profile" class="back-link">← Mon profil</a>
        <h1>📋 Mon activité de connexion</h1>
        <p class="subtitle">Historique de vos 90 derniers jours</p>
      </div>

      <div class="security-notice">
        🔐 Si vous ne reconnaissez pas une connexion, <a routerLink="/profile">changez votre mot de passe immédiatement</a>.
      </div>

      <app-skeleton-loader *ngIf="loading()" variant="table" [count]="10"></app-skeleton-loader>

      <div class="table-wrapper" *ngIf="!loading()">
        <table class="data-table">
          <thead>
            <tr>
              <th>Date</th>
              <th>Heure</th>
              <th>Événement</th>
              <th class="hide-mobile">Appareil</th>
              <th class="hide-mobile">Ville</th>
            </tr>
          </thead>
          <tbody>
            <tr *ngFor="let log of logs()">
              <td>{{ log.created_at | date:'dd/MM/yyyy' }}</td>
              <td>{{ log.created_at | date:'HH:mm' }}</td>
              <td>
                <span class="badge" [ngClass]="eventClass(log.event_type)">
                  {{ eventLabel(log.event_type) }}
                </span>
              </td>
              <td class="hide-mobile">{{ log.user_agent ?? '—' }}</td>
              <td class="hide-mobile">{{ log.city ?? '—' }}</td>
            </tr>
          </tbody>
        </table>
        <div *ngIf="logs().length === 0" class="empty-msg">Aucune activité à afficher.</div>
      </div>
    </main>
    <app-footer></app-footer>
  `,
  styles: [`
    .activity-container { max-width: 900px; margin: 0 auto; padding: 1.5rem 1rem; }
    .page-header h1 { font-size: 1.4rem; font-weight: 700; margin: 0; }
    .subtitle { color: #6b7280; font-size: 0.9rem; margin: 0.25rem 0 1rem; }
    .back-link { color: #2563eb; text-decoration: none; font-size: 0.9rem; display: inline-block; margin-bottom: 0.5rem; }
    .security-notice { background: #eff6ff; border: 1px solid #bfdbfe; border-radius: 8px; padding: 0.875rem 1rem; margin-bottom: 1.5rem; font-size: 0.9rem; color: #1e40af; a { color: #1d4ed8; font-weight: 600; } }
    .table-wrapper { overflow-x: auto; }
    .data-table { width: 100%; border-collapse: collapse; background: #fff; border-radius: 12px; overflow: hidden; box-shadow: 0 1px 4px rgba(0,0,0,0.08);
      th { background: #f9fafb; padding: 0.875rem 1rem; text-align: left; font-size: 0.8rem; font-weight: 600; text-transform: uppercase; color: #6b7280; border-bottom: 1px solid #e5e7eb; }
      td { padding: 0.875rem 1rem; border-bottom: 1px solid #f3f4f6; }
      tr:last-child td { border-bottom: none; }
    }
    .badge { display: inline-block; padding: 3px 10px; border-radius: 9999px; font-size: 0.75rem; font-weight: 600;
      &.badge--green { background: #dcfce7; color: #15803d; }
      &.badge--red   { background: #fee2e2; color: #b91c1c; }
      &.badge--gray  { background: #f3f4f6; color: #6b7280; }
      &.badge--blue  { background: #dbeafe; color: #1d4ed8; }
    }
    .empty-msg { text-align: center; padding: 3rem; color: #9ca3af; }
    @media (max-width: 768px) { .hide-mobile { display: none; } }
  `]
})
export class MyActivityComponent implements OnInit {
  private api = inject(ApiService);
  logs = signal<ConnectionLog[]>([]);
  loading = signal(true);

  ngOnInit(): void {
    this.api.get<ConnectionLog[]>('/users/me/connection-logs', { days: 90 }).subscribe({
      next: res => { if (res.success) this.logs.set(res.data); this.loading.set(false); },
      error: () => this.loading.set(false)
    });
  }

  eventClass(type: string | undefined): string {
    if (!type) return 'badge--gray';
    if (type.includes('success') || type.includes('unlock')) return 'badge--green';
    if (type.includes('failed') || type.includes('locked')) return 'badge--red';
    if (type.includes('refresh')) return 'badge--blue';
    return 'badge--gray';
  }

  eventLabel(type: string | undefined): string {
    if (!type) return '—';
    const map: Record<string, string> = {
      login_success: 'Connexion réussie', login_failed: 'Connexion échouée',
      logout: 'Déconnexion', token_refresh: 'Renouvellement session',
      password_reset_request: 'Reset demandé', password_reset_success: 'MDP modifié',
      account_locked: 'Compte verrouillé', account_unlocked: 'Compte déverrouillé'
    };
    return map[type] ?? type;
  }
}
