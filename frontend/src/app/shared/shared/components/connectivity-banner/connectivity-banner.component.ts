// Nathanael Ketsiam — PharmaGeo CM — connectivity-banner.component.ts
// REWRITE v5.1 : Clinical Vault dark mode
//   • #fef2f2 / #fffbeb (fonds light) → transparences sombres
//   • #991b1b / #92400e (textes light) → --pg-error / #f59e0b
import { Component, OnInit, OnDestroy, signal } from '@angular/core';
import { NgIf } from '@angular/common';

@Component({
  selector: 'app-connectivity-banner',
  standalone: true,
  imports: [NgIf],
  template: `
    <div
      *ngIf="status() !== 'online'"
      class="conn-banner conn-banner--{{ status() }}"
      role="alert"
      aria-live="assertive">

      <ng-container *ngIf="status() === 'offline'">
        <span class="material-symbols-outlined conn-banner__icon">wifi_off</span>
        <span>Hors ligne — Données en cache. Dernière sync : {{ lastUpdate() }}</span>
      </ng-container>

      <ng-container *ngIf="status() === 'slow'">
        <span class="material-symbols-outlined conn-banner__icon">signal_wifi_statusbar_not_connected</span>
        <span>Connexion lente — Les données peuvent être incomplètes</span>
      </ng-container>

    </div>
  `,
  styles: [`
    .conn-banner {
      position: sticky;
      top: 0;
      z-index: 8000;
      padding: 0.5rem 1.25rem;
      text-align: center;
      font-size: 0.8125rem;
      font-weight: 600;
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 0.5rem;
    }

    /* ✅ Dark — était: background: #fef2f2; color: #991b1b */
    .conn-banner--offline {
      background: rgba(255, 75, 75, 0.1);
      color: var(--pg-error, #ffb4ab);
      border-bottom: 1px solid rgba(255, 75, 75, 0.2);
    }

    /* ✅ Dark — était: background: #fffbeb; color: #92400e */
    .conn-banner--slow {
      background: rgba(245, 158, 11, 0.08);
      color: #f59e0b;
      border-bottom: 1px solid rgba(245, 158, 11, 0.15);
    }

    .conn-banner__icon {
      font-size: 16px;
      font-variation-settings: 'FILL' 0, 'wght' 400, 'GRAD' 0, 'opsz' 20;
    }
  `]
})
export class ConnectivityBannerComponent implements OnInit, OnDestroy {
  status     = signal<'online' | 'offline' | 'slow'>('online');
  lastUpdate = signal<string>('—');
  private listeners: (() => void)[] = [];

  ngOnInit(): void {
    const onOnline = () => this.status.set('online');
    const onOffline = () => {
      this.status.set('offline');
      this.lastUpdate.set(new Date().toLocaleTimeString('fr-FR'));
    };
    window.addEventListener('online', onOnline);
    window.addEventListener('offline', onOffline);
    this.listeners = [
      () => window.removeEventListener('online', onOnline),
      () => window.removeEventListener('offline', onOffline),
    ];
    if (!navigator.onLine) onOffline();
  }

  ngOnDestroy(): void { this.listeners.forEach(fn => fn()); }
}
