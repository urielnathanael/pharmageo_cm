// Nathanael Ketsiam — PharmaGeo CM — empty-state.component.ts
// REWRITE v5.1 : Clinical Vault dark mode
//   • Couleurs hardcodées (#111827, #6b7280, #2563eb) → CSS vars dark
//   • Icône dans un container glassmorphic
//   • Bouton CTA gradient teal (signature Clinical Vault)
import { Component, Input, Output, EventEmitter } from '@angular/core';
import { NgIf } from '@angular/common';

@Component({
  selector: 'app-empty-state',
  standalone: true,
  imports: [NgIf],
  template: `
    <div class="empty-state">

      <!-- Icône dans un cercle glassmorphic -->
      <div class="empty-state__icon-wrap">
        <span class="empty-state__icon">{{ icon }}</span>
      </div>

      <!-- Textes -->
      <h3 class="empty-state__title">{{ title }}</h3>
      <p class="empty-state__message" *ngIf="message">{{ message }}</p>

      <!-- CTA optionnel -->
      <button
        *ngIf="ctaLabel"
        class="empty-state__cta"
        (click)="ctaClick.emit()">
        {{ ctaLabel }}
      </button>

    </div>
  `,
  styles: [`
    /* ── Conteneur centré ── */
    .empty-state {
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      padding: 3.5rem 1.5rem;
      text-align: center;
      gap: 1rem;
    }

    /* ── Icône ── */
    .empty-state__icon-wrap {
      width: 72px;
      height: 72px;
      display: flex;
      align-items: center;
      justify-content: center;
      background: var(--pg-surface-container, #1e2023);
      border: 1px solid rgba(60, 74, 67, 0.2);
      border-radius: var(--pg-radius-lg, 0.75rem);
      margin-bottom: 0.25rem;
      /* Subtile lueur teal */
      box-shadow: 0 0 24px rgba(66, 229, 176, 0.06);
    }

    .empty-state__icon {
      font-size: 2.25rem;
      line-height: 1;
    }

    /* ── Titre ── */
    .empty-state__title {
      font-size: 1.0625rem;
      font-weight: 700;
      /* ✅ CSS var dark — était: color: #111827 (illisible sur fond sombre) */
      color: var(--pg-on-surface, #e2e2e6);
      margin: 0;
      letter-spacing: -0.01em;
    }

    /* ── Message ── */
    .empty-state__message {
      /* ✅ CSS var dark — était: color: #6b7280 (trop clair sur fond sombre) */
      color: var(--pg-on-surface-muted, #bbcac1);
      font-size: 0.875rem;
      line-height: 1.6;
      margin: 0;
      max-width: 340px;
    }

    /* ── Bouton CTA ── */
    .empty-state__cta {
      min-height: 44px;
      padding: 0 1.375rem;
      /* ✅ Gradient teal Clinical Vault — était: #2563eb (bleu light mode) */
      background: linear-gradient(
        135deg,
        var(--pg-primary, #42e5b0) 0%,
        var(--pg-primary-container, #00c896) 100%
      );
      color: var(--pg-on-primary, #003828);
      border: none;
      border-radius: var(--pg-radius-md, 0.5rem);
      font-size: 0.875rem;
      font-weight: 700;
      font-family: inherit;
      cursor: pointer;
      transition: opacity 0.18s, transform 0.15s;
      margin-top: 0.25rem;
    }

    .empty-state__cta:hover  { opacity: 0.88; }
    .empty-state__cta:active { transform: scale(0.97); }
  `]
})
export class EmptyStateComponent {
  @Input() icon     = '📭';
  @Input() title    = 'Aucun résultat';
  @Input() message  = '';
  @Input() ctaLabel = '';
  @Output() ctaClick = new EventEmitter<void>();
}
