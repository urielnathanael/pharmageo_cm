// Nathanael Ketsiam — PharmaGeo CM — loading-spinner.component.ts
// REWRITE v5.1 : Clinical Vault dark mode
//   • Box blanche (#fff) → glassmorphism surface-high
//   • Spinner bleu (#2563eb) → anneau teal (#42e5b0 / #00c896)
//   • Texte #374151 (light) → --pg-on-surface (dark)
//   • Overlay rgba(0,0,0,0.45) conservé — correct pour les deux thèmes
import { Component, Input } from '@angular/core';
import { NgIf } from '@angular/common';

@Component({
  selector: 'app-loading-spinner',
  standalone: true,
  imports: [NgIf],
  template: `
    <div *ngIf="show" class="spinner-overlay" role="status" aria-label="Chargement en cours">
      <div class="spinner-box">

        <!-- Anneau teal Clinical Vault -->
        <div class="spinner-ring">
          <div class="spinner-ring__track"></div>
          <div class="spinner-ring__fill"></div>
        </div>

        <!-- Texte optionnel -->
        <p class="spinner-text" *ngIf="label">{{ label }}</p>

      </div>
    </div>
  `,
  styles: [`
    /* ── Overlay ── */
    .spinner-overlay {
      position: fixed;
      inset: 0;
      background: rgba(0, 0, 0, 0.55);
      /* Léger backdrop-blur pour cohérence avec les modales Clinical Vault */
      backdrop-filter: blur(4px);
      -webkit-backdrop-filter: blur(4px);
      display: flex;
      align-items: center;
      justify-content: center;
      z-index: 9000;
    }

    /* ── Box glassmorphic ── */
    .spinner-box {
      /* ✅ Dark glass — était: background: #fff */
      background: rgba(40, 42, 45, 0.88);
      backdrop-filter: blur(20px);
      -webkit-backdrop-filter: blur(20px);
      border: 1px solid rgba(60, 74, 67, 0.2);
      border-radius: var(--pg-radius-lg, 0.75rem);
      padding: 2rem 2.5rem;
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 1.25rem;
      box-shadow: 0 24px 48px rgba(0, 0, 0, 0.5);
      min-width: 120px;
    }

    /* ── Anneau spinner ── */
    .spinner-ring {
      position: relative;
      width: 48px;
      height: 48px;
    }

    .spinner-ring__track {
      position: absolute;
      inset: 0;
      border-radius: 50%;
      /* Piste grise subtile */
      border: 3px solid var(--pg-surface-high, #282a2d);
    }

    .spinner-ring__fill {
      position: absolute;
      inset: 0;
      border-radius: 50%;
      /* ✅ Teal Clinical Vault — était: border-top-color: #2563eb */
      border: 3px solid transparent;
      border-top-color: var(--pg-primary, #42e5b0);
      border-right-color: var(--pg-primary-container, #00c896);
      animation: spinner-rotate 0.75s linear infinite;
      /* Subtile lueur teal */
      filter: drop-shadow(0 0 6px rgba(66, 229, 176, 0.4));
    }

    @keyframes spinner-rotate {
      to { transform: rotate(360deg); }
    }

    /* ── Texte ── */
    .spinner-text {
      /* ✅ Dark — était: color: #374151 */
      color: var(--pg-on-surface-muted, #bbcac1);
      font-size: 0.875rem;
      font-weight: 500;
      margin: 0;
      white-space: nowrap;
    }
  `]
})
export class LoadingSpinnerComponent {
  @Input() show  = false;
  @Input() label = 'Chargement...';
}
