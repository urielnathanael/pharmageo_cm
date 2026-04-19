// ============================================================
// PharmaGeo CM — Configuration 2FA (QR Code + activation)
// Fichier    : frontend/src/app/features/auth/setup-2fa.component.ts
// Auteur     : Nathanael Ketsiam
// Version    : 1.0 | Avril 2026
// Description: Page pour configurer le 2FA TOTP.
//   Étape 1 : Afficher le QR code / URI TOTP
//   Étape 2 : Confirmer avec le premier code TOTP
//   Étape 3 : Afficher les codes de secours (une seule fois)
// RÈGLE 6 : 2FA obligatoire pour admins et pharmaciens
// ============================================================

import { Component, OnInit, inject, signal } from '@angular/core';
import { ReactiveFormsModule, FormBuilder, Validators } from '@angular/forms';
import { RouterLink, Router } from '@angular/router';
import { NgIf, NgFor } from '@angular/common';
import { ApiService } from '../../core/services/api.service';
import { ToastService } from '../../core/services/toast.service';
import { AuthService } from '../../core/services/auth.service';

type Step = 'loading' | 'scan' | 'confirm' | 'backup' | 'done';

@Component({
  selector: 'app-setup-2fa',
  standalone: true,
  imports: [ReactiveFormsModule, RouterLink, NgIf, NgFor],
  template: `
    <div class="auth-page">
      <div class="auth-card">
        <div class="auth-logo">💊 PharmaGeo CM</div>
        <h1>Configuration 2FA</h1>

        <!-- Chargement -->
        <div *ngIf="step() === 'loading'" class="center">
          <div class="spinner"></div>
          <p class="auth-sub">Génération du secret TOTP…</p>
        </div>

        <!-- Étape 1 : Scanner le QR code -->
        <div *ngIf="step() === 'scan'">
          <div class="step-indicator">
            <span class="step active">1</span>
            <span class="step-line"></span>
            <span class="step">2</span>
            <span class="step-line"></span>
            <span class="step">3</span>
          </div>
          <p class="auth-sub">
            Scannez ce code QR avec <strong>Google Authenticator</strong>
            ou <strong>Authy</strong>.
          </p>
          <!-- QR Code image (si backend le génère) -->
          <div *ngIf="qrBase64()" class="qr-container">
            <img [src]="'data:image/png;base64,' + qrBase64()" alt="QR Code 2FA" class="qr-img" />
          </div>
          <!-- Fallback : afficher l'URI -->
          <div *ngIf="!qrBase64() && totpUri()" class="uri-box">
            <p class="uri-label">Entrez manuellement dans l'app :</p>
            <code class="uri-code">{{ totpUri() }}</code>
          </div>
          <!-- Afficher le secret brut en dernier recours -->
          <div *ngIf="!qrBase64() && !totpUri()" class="uri-box">
            <p class="uri-label">Secret TOTP (saisie manuelle) :</p>
            <code class="uri-code">{{ secretClair() }}</code>
          </div>

          <button class="btn-submit" (click)="goToConfirm()">
            J'ai scanné le code →
          </button>
        </div>

        <!-- Étape 2 : Saisir le premier code TOTP -->
        <div *ngIf="step() === 'confirm'">
          <div class="step-indicator">
            <span class="step done-step">✓</span>
            <span class="step-line"></span>
            <span class="step active">2</span>
            <span class="step-line"></span>
            <span class="step">3</span>
          </div>
          <p class="auth-sub">
            Saisissez le code à 6 chiffres généré par votre application
            pour confirmer l'activation.
          </p>
          <form [formGroup]="confirmForm" (ngSubmit)="activate()" novalidate>
            <div class="otp-container">
              <input
                formControlName="code"
                type="text" inputmode="numeric"
                maxlength="6" placeholder="000000"
                class="otp-input"
                autocomplete="one-time-code"
              />
            </div>
            <button type="submit" class="btn-submit" [disabled]="confirmForm.invalid || loading()">
              {{ loading() ? 'Activation…' : 'Activer le 2FA' }}
            </button>
          </form>
          <button class="back-btn" (click)="step.set('scan')">← Revenir au QR code</button>
        </div>

        <!-- Étape 3 : Codes de secours -->
        <div *ngIf="step() === 'backup'">
          <div class="step-indicator">
            <span class="step done-step">✓</span>
            <span class="step-line"></span>
            <span class="step done-step">✓</span>
            <span class="step-line"></span>
            <span class="step active">3</span>
          </div>
          <div class="success-banner">
            <span>✓</span> 2FA activé avec succès !
          </div>
          <p class="auth-sub warning-text">
            ⚠️ Conservez ces codes de secours en lieu sûr.
            Chacun ne peut être utilisé <strong>qu'une seule fois</strong>.
            Ils permettent l'accès si vous perdez votre téléphone.
          </p>
          <div class="backup-grid">
            <code *ngFor="let c of backupCodes()" class="backup-code">{{ c }}</code>
          </div>
          <button class="btn-submit" (click)="terminer()">
            J'ai sauvegardé mes codes →
          </button>
          <p class="hint">Ces codes ne seront plus affichés.</p>
        </div>

        <!-- Terminé -->
        <div *ngIf="step() === 'done'" class="center">
          <div class="icon-circle success-circle">✓</div>
          <h2>2FA configuré !</h2>
          <p class="auth-sub">Votre compte est maintenant protégé par l'authentification à deux facteurs.</p>
          <a routerLink="/profile" class="btn-submit">Retour au profil</a>
        </div>

        <p class="back"><a routerLink="/profile">← Retour au profil</a></p>
      </div>
    </div>
  `,
  styles: [`
    .auth-page {
      min-height: 100vh; display: flex; align-items: center; justify-content: center;
      background: var(--pg-background, #f0f4f8); padding: 1.5rem; font-family: 'Inter', sans-serif;
    }
    .auth-card {
      width: 100%; max-width: 460px; background: #fff; border-radius: 16px;
      padding: 2rem; box-shadow: 0 4px 24px rgba(0,0,0,.1);
    }
    .auth-logo { text-align: center; font-size: 1.4rem; font-weight: 800; color: #1e3a5f; margin-bottom: 0.5rem; }
    h1 { text-align: center; font-size: 1.25rem; font-weight: 700; color: #1e3a5f; margin: 0 0 1.25rem; }
    h2 { text-align: center; font-size: 1.1rem; font-weight: 700; color: #16a34a; margin: 0; }
    .auth-sub { color: #64748b; font-size: 0.875rem; line-height: 1.6; margin-bottom: 1.25rem; }
    .warning-text { color: #92400e; }
    .center { display: flex; flex-direction: column; align-items: center; gap: 1rem; text-align: center; }

    /* Step indicator */
    .step-indicator {
      display: flex; align-items: center; justify-content: center;
      gap: 0.25rem; margin-bottom: 1.5rem;
    }
    .step {
      width: 32px; height: 32px; border-radius: 50%; border: 2px solid #e2e8f0;
      display: flex; align-items: center; justify-content: center;
      font-size: 0.8rem; font-weight: 700; color: #94a3b8; background: #fff;
    }
    .step.active { background: #1e3a5f; color: #fff; border-color: #1e3a5f; }
    .step.done-step { background: #16a34a; color: #fff; border-color: #16a34a; }
    .step-line { flex: 1; height: 2px; background: #e2e8f0; max-width: 40px; }

    /* QR code */
    .qr-container { display: flex; justify-content: center; margin-bottom: 1.25rem; }
    .qr-img { width: 180px; height: 180px; border: 2px solid #e2e8f0; border-radius: 8px; }
    .uri-box {
      background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px;
      padding: 0.875rem 1rem; margin-bottom: 1.25rem;
    }
    .uri-label { font-size: 0.75rem; color: #64748b; margin: 0 0 0.4rem; font-weight: 600; }
    .uri-code {
      font-family: monospace; font-size: 0.78rem; color: #1e3a5f;
      word-break: break-all; display: block;
    }

    /* OTP input */
    .otp-container { margin-bottom: 1.25rem; }
    .otp-input {
      width: 100%; height: 64px; text-align: center; font-size: 2rem;
      letter-spacing: 0.5rem; font-weight: 700; color: #1e3a5f;
      border: 2px solid #d1d5db; border-radius: 10px;
      padding: 0; outline: none; box-sizing: border-box;
      transition: border-color 0.2s;
    }
    .otp-input:focus { border-color: #1e3a5f; }

    /* Backup codes */
    .success-banner {
      background: #dcfce7; border: 1px solid #86efac; color: #166534;
      padding: 0.75rem 1rem; border-radius: 8px; text-align: center;
      font-weight: 600; font-size: 0.9rem; margin-bottom: 1rem;
    }
    .backup-grid {
      display: grid; grid-template-columns: 1fr 1fr; gap: 0.5rem;
      margin-bottom: 1.25rem;
    }
    .backup-code {
      background: #f1f5f9; border: 1px solid #e2e8f0; border-radius: 6px;
      padding: 0.5rem 0.75rem; font-family: monospace; font-size: 0.875rem;
      text-align: center; color: #1e3a5f; font-weight: 700;
      letter-spacing: 0.1em;
    }
    .hint { text-align: center; font-size: 0.78rem; color: #94a3b8; margin-top: 0.5rem; }

    /* Spinner */
    .spinner {
      width: 40px; height: 40px; border: 3px solid #e2e8f0;
      border-top-color: #1e3a5f; border-radius: 50%;
      animation: spin 0.8s linear infinite;
    }
    @keyframes spin { to { transform: rotate(360deg); } }

    /* Boutons */
    .btn-submit {
      display: block; width: 100%; min-height: 48px;
      background: #1e3a5f; color: #fff; border: none;
      border-radius: 10px; font-size: 0.95rem; font-weight: 700;
      cursor: pointer; text-align: center; text-decoration: none;
      line-height: 48px; transition: opacity 0.2s;
    }
    .btn-submit:disabled { opacity: 0.5; cursor: not-allowed; }
    .btn-submit:not(:disabled):hover { opacity: 0.85; }
    .back-btn {
      display: block; width: 100%; margin-top: 0.75rem;
      background: none; border: none; color: #64748b;
      font-size: 0.875rem; cursor: pointer; text-align: center;
    }
    .icon-circle {
      width: 56px; height: 56px; border-radius: 50%; display: flex;
      align-items: center; justify-content: center;
      font-size: 1.5rem; font-weight: 700;
    }
    .success-circle { background: #dcfce7; color: #16a34a; }
    .back { text-align: center; margin-top: 1.5rem; }
    .back a { color: #2563eb; font-size: 0.875rem; text-decoration: none; }
  `]
})
export class Setup2FAComponent implements OnInit {
  private api   = inject(ApiService);
  private toast = inject(ToastService);
  private auth  = inject(AuthService);
  private router = inject(Router);
  private fb    = inject(FormBuilder);

  step        = signal<Step>('loading');
  loading     = signal(false);
  secretClair = signal('');
  totpUri     = signal('');
  qrBase64    = signal('');
  backupCodes = signal<string[]>([]);

  confirmForm = this.fb.group({
    code: ['', [Validators.required, Validators.minLength(6), Validators.maxLength(6),
                Validators.pattern('[0-9]{6}')]]
  });

  ngOnInit(): void {
    this.api.post<any>('/auth/2fa/setup', {}).subscribe({
      next: res => {
        if (res.success) {
          this.secretClair.set(res.data.secret    || '');
          this.totpUri.set(    res.data.totp_uri  || '');
          this.qrBase64.set(   res.data.qr_base64 || '');
          this.step.set('scan');
        }
      },
      error: err => {
        this.toast.error(err.userMessage || 'Erreur lors de la génération du secret.');
        this.step.set('scan'); // Afficher quand même (peut retenter)
      }
    });
  }

  goToConfirm(): void { this.step.set('confirm'); }

  activate(): void {
    if (this.confirmForm.invalid) return;
    this.loading.set(true);

    this.api.post<any>('/auth/2fa/activate', {
      secret:            this.secretClair(),
      code_confirmation: this.confirmForm.value.code,
    }).subscribe({
      next: res => {
        if (res.success) {
          this.backupCodes.set(res.data.backup_codes || []);
          this.step.set('backup');
        }
        this.loading.set(false);
      },
      error: err => {
        this.toast.error(err.userMessage || 'Code incorrect. Vérifiez votre application.');
        this.loading.set(false);
      }
    });
  }

  terminer(): void { this.step.set('done'); }
}
