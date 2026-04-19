// ============================================================
// PharmaGeo CM — Vérification email (page de confirmation)
// Fichier    : frontend/src/app/features/auth/verify-email.component.ts
// Auteur     : Nathanael Ketsiam
// Version    : 1.0 | Avril 2026
// Description: Page appelée depuis le lien envoyé par email.
//              Lit le token depuis le query param ?token=XXX
//              et appelle GET /api/v1/auth/verify-email
// ============================================================

import { Component, OnInit, inject, signal } from '@angular/core';
import { RouterLink, ActivatedRoute, Router } from '@angular/router';
import { NgIf } from '@angular/common';
import { ApiService } from '../../core/services/api.service';

type VerifyState = 'loading' | 'success' | 'error' | 'expired' | 'already';

@Component({
  selector: 'app-verify-email',
  standalone: true,
  imports: [RouterLink, NgIf],
  template: `
    <div class="auth-page">
      <div class="auth-card">
        <div class="auth-logo">💊 PharmaGeo CM</div>

        <!-- Chargement -->
        <div *ngIf="state() === 'loading'" class="state-block">
          <div class="spinner"></div>
          <h1>Vérification en cours…</h1>
          <p class="auth-sub">Validation de votre adresse email.</p>
        </div>

        <!-- Succès -->
        <div *ngIf="state() === 'success'" class="state-block">
          <div class="icon-circle success-circle">✓</div>
          <h1>Email confirmé !</h1>
          <p class="auth-sub">
            Votre adresse email a été vérifiée avec succès.
            Vous pouvez maintenant vous connecter.
          </p>
          <a routerLink="/login" class="btn-submit">Se connecter</a>
        </div>

        <!-- Déjà vérifié -->
        <div *ngIf="state() === 'already'" class="state-block">
          <div class="icon-circle already-circle">✓</div>
          <h1>Déjà confirmé</h1>
          <p class="auth-sub">Votre email est déjà vérifié. Connectez-vous.</p>
          <a routerLink="/login" class="btn-submit">Se connecter</a>
        </div>

        <!-- Expiré -->
        <div *ngIf="state() === 'expired'" class="state-block">
          <div class="icon-circle error-circle">⏱</div>
          <h1>Lien expiré</h1>
          <p class="auth-sub">Ce lien de confirmation a expiré (valide 24h).</p>
          <button class="btn-submit" (click)="renvoyerLien()" [disabled]="sending()">
            {{ sending() ? 'Envoi en cours…' : 'Recevoir un nouveau lien' }}
          </button>
          <p *ngIf="sentSuccess()" class="success-msg">Nouveau lien envoyé à {{ email() }}</p>
        </div>

        <!-- Erreur générique -->
        <div *ngIf="state() === 'error'" class="state-block">
          <div class="icon-circle error-circle">✕</div>
          <h1>Lien invalide</h1>
          <p class="auth-sub">
            Ce lien de vérification est invalide ou a déjà été utilisé.
          </p>
          <a routerLink="/register" class="btn-submit">Créer un nouveau compte</a>
        </div>

        <p class="back"><a routerLink="/login">← Retour à la connexion</a></p>
      </div>
    </div>
  `,
  styles: [`
    .auth-page {
      min-height: 100vh; display: flex; align-items: center; justify-content: center;
      background: var(--pg-background, #f0f4f8); padding: 1.5rem; font-family: 'Inter', sans-serif;
    }
    .auth-card {
      width: 100%; max-width: 420px; background: #fff; border-radius: 16px;
      padding: 2.5rem 2rem; box-shadow: 0 4px 24px rgba(0,0,0,.1); text-align: center;
    }
    .auth-logo { font-size: 1.5rem; font-weight: 800; color: #1e3a5f; margin-bottom: 1.5rem; }
    .state-block { display: flex; flex-direction: column; align-items: center; gap: 1rem; }
    h1 { font-size: 1.3rem; font-weight: 700; color: #1e3a5f; margin: 0; }
    .auth-sub { font-size: 0.9rem; color: #64748b; margin: 0; line-height: 1.6; }

    .icon-circle {
      width: 64px; height: 64px; border-radius: 50%; display: flex;
      align-items: center; justify-content: center;
      font-size: 1.75rem; font-weight: 700;
    }
    .success-circle { background: #dcfce7; color: #16a34a; }
    .already-circle  { background: #e0f2fe; color: #0284c7; }
    .error-circle    { background: #fee2e2; color: #dc2626; }

    .spinner {
      width: 44px; height: 44px; border: 4px solid #e2e8f0;
      border-top-color: #1e3a5f; border-radius: 50%;
      animation: spin 0.8s linear infinite;
    }
    @keyframes spin { to { transform: rotate(360deg); } }

    .btn-submit {
      display: block; width: 100%; min-height: 48px;
      background: #1e3a5f; color: #fff; border: none;
      border-radius: 10px; font-size: 0.95rem; font-weight: 700;
      cursor: pointer; text-decoration: none; line-height: 48px;
      margin-top: 0.5rem; transition: opacity 0.2s;
    }
    .btn-submit:disabled { opacity: 0.5; cursor: not-allowed; }
    .btn-submit:not(:disabled):hover { opacity: 0.85; }

    .success-msg {
      background: #dcfce7; border: 1px solid #86efac; color: #166534;
      padding: 0.75rem 1rem; border-radius: 8px; font-size: 0.875rem;
    }
    .back { margin-top: 1.5rem; }
    .back a { color: #2563eb; font-size: 0.875rem; text-decoration: none; }
  `]
})
export class VerifyEmailComponent implements OnInit {
  private api   = inject(ApiService);
  private route = inject(ActivatedRoute);

  state       = signal<VerifyState>('loading');
  sending     = signal(false);
  sentSuccess = signal(false);
  email       = signal('');

  ngOnInit(): void {
    const token = this.route.snapshot.queryParams['token'];
    if (!token) {
      this.state.set('error');
      return;
    }

    this.api.get<{ email?: string }>(`/auth/verify-email`, { token }).subscribe({
      next: res => {
        if (res.success) {
          if (res.message?.includes('déjà')) {
            this.state.set('already');
          } else {
            this.state.set('success');
          }
        } else {
          this.state.set('error');
        }
      },
      error: err => {
        const detail = err?.error?.detail || '';
        if (detail.includes('expiré')) {
          this.state.set('expired');
        } else {
          this.state.set('error');
        }
      }
    });
  }

  renvoyerLien(): void {
    const email = this.email() || prompt('Votre adresse email :') || '';
    if (!email) return;
    this.sending.set(true);
    this.api.post('/auth/resend-verification', { email }).subscribe({
      next: () => {
        this.sentSuccess.set(true);
        this.sending.set(false);
        this.email.set(email);
      },
      error: () => {
        this.sentSuccess.set(true); // Réponse identique (anti-énumération)
        this.sending.set(false);
      }
    });
  }
}
