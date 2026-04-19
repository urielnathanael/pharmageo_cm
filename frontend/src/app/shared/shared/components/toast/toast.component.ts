// Nathanael Ketsiam — PharmaGeo CM — toast.component.ts
// REWRITE v5.1 : Clinical Vault dark mode
//   • Fond glassmorphism sur --pg-surface-high au lieu de couleurs solides light
//   • Barre latérale colorée (teal/error/warning/blue) au lieu du fond plein
//   • Animation slideIn depuis la droite, fadeOut à la disparition
//   • Icônes Material Symbols à la place des emoji
import { Component, inject } from '@angular/core';
import { NgFor } from '@angular/common';
import { ToastService, Toast } from '../../../core/services/toast.service';

@Component({
  selector: 'app-toast',
  standalone: true,
  imports: [NgFor],
  template: `
    <div class="toast-container" aria-live="polite" aria-atomic="false">
      <div
        *ngFor="let toast of toastService.toasts(); trackBy: trackById"
        class="toast toast--{{ toast.type }}"
        role="alert"
        (click)="toastService.dismiss(toast.id)">

        <!-- Barre latérale colorée (signature Clinical Vault) -->
        <div class="toast__bar"></div>

        <!-- Icône -->
        <span class="material-symbols-outlined toast__icon">{{ icon(toast) }}</span>

        <!-- Message -->
        <span class="toast__message">{{ toast.message }}</span>

        <!-- Bouton fermer -->
        <button
          class="toast__close"
          aria-label="Fermer la notification"
          (click)="$event.stopPropagation(); toastService.dismiss(toast.id)">
          <span class="material-symbols-outlined">close</span>
        </button>
      </div>
    </div>
  `,
  styles: [`
    /* ── Container ── */
    .toast-container {
      position: fixed;
      top: 1.25rem;
      right: 1.25rem;
      z-index: 9999;
      display: flex;
      flex-direction: column;
      gap: 0.625rem;
      max-width: 380px;
      width: calc(100vw - 2.5rem);
    }

    /* ── Toast base ── */
    .toast {
      display: flex;
      align-items: center;
      gap: 0.75rem;
      padding: 0.875rem 1rem 0.875rem 0;
      border-radius: var(--pg-radius-lg, 0.75rem);
      background: rgba(40, 42, 45, 0.92);
      backdrop-filter: blur(20px);
      -webkit-backdrop-filter: blur(20px);
      border: 1px solid rgba(60, 74, 67, 0.2);
      box-shadow: 0 8px 32px rgba(0, 0, 0, 0.45), 0 0 0 1px rgba(255,255,255,0.04);
      cursor: pointer;
      overflow: hidden;
      position: relative;
      animation: toast-in 0.28s cubic-bezier(0.34, 1.56, 0.64, 1) both;
    }

    @keyframes toast-in {
      from { transform: translateX(calc(100% + 1.25rem)); opacity: 0; }
      to   { transform: translateX(0); opacity: 1; }
    }

    /* ── Barre latérale colorée ── */
    .toast__bar {
      position: absolute;
      left: 0;
      top: 0;
      bottom: 0;
      width: 3px;
      border-radius: 3px 0 0 3px;
    }

    .toast--success .toast__bar { background: var(--pg-primary, #42e5b0); }
    .toast--error   .toast__bar { background: var(--pg-error, #ffb4ab); }
    .toast--warning .toast__bar { background: #f59e0b; }
    .toast--info    .toast__bar { background: var(--pg-secondary, #adc6ff); }

    /* ── Icône ── */
    .toast__icon {
      font-size: 18px;
      flex-shrink: 0;
      margin-left: 1rem;
      font-variation-settings: 'FILL' 1, 'wght' 400, 'GRAD' 0, 'opsz' 20;
    }

    .toast--success .toast__icon { color: var(--pg-primary, #42e5b0); }
    .toast--error   .toast__icon { color: var(--pg-error, #ffb4ab); }
    .toast--warning .toast__icon { color: #f59e0b; }
    .toast--info    .toast__icon { color: var(--pg-secondary, #adc6ff); }

    /* ── Message ── */
    .toast__message {
      flex: 1;
      font-size: 0.875rem;
      font-weight: 500;
      color: var(--pg-on-surface, #e2e2e6);
      line-height: 1.45;
    }

    /* ── Bouton fermer ── */
    .toast__close {
      display: flex;
      align-items: center;
      justify-content: center;
      width: 28px;
      height: 28px;
      flex-shrink: 0;
      background: transparent;
      border: none;
      border-radius: var(--pg-radius-sm, 0.25rem);
      color: var(--pg-on-surface-muted, #bbcac1);
      cursor: pointer;
      transition: background 0.15s, color 0.15s;
      margin-right: 0.25rem;

      .material-symbols-outlined { font-size: 16px; }
    }

    .toast__close:hover {
      background: rgba(255, 255, 255, 0.08);
      color: var(--pg-on-surface, #e2e2e6);
    }

    /* ── Hover global ── */
    .toast:hover {
      background: rgba(50, 52, 55, 0.95);
      border-color: rgba(60, 74, 67, 0.35);
    }
  `]
})
export class ToastComponent {
  toastService = inject(ToastService);

  trackById(_: number, t: Toast): number { return t.id; }

  icon(t: Toast): string {
    const map: Record<Toast['type'], string> = {
      success: 'check_circle',
      error:   'error',
      warning: 'warning',
      info:    'info',
    };
    return map[t.type] ?? 'info';
  }
}
