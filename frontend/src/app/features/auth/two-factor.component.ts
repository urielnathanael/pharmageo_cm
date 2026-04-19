// ============================================================
// PharmaGeo CM — Étape 2FA (saisie code TOTP)
// Fichier    : frontend/src/app/features/auth/two-factor.component.ts
// Auteur     : Nathanael Ketsiam
// Version    : 1.0 | Avril 2026
// Description: Saisie du code TOTP 6 chiffres après le login.
//              Reçoit le temp_token via queryParam depuis login.component.
//              Appelle POST /api/v1/auth/2fa/verify
// ============================================================

import { Component, OnInit, inject, signal } from '@angular/core';
import { ReactiveFormsModule, FormBuilder, Validators, AbstractControl } from '@angular/forms';
import { RouterLink, ActivatedRoute, Router } from '@angular/router';
import { NgIf } from '@angular/common';
import { ApiService } from '../../core/services/api.service';
import { AuthService } from '../../core/services/auth.service';
import { ToastService } from '../../core/services/toast.service';

@Component({
  selector: 'app-two-factor',
  standalone: true,
  imports: [ReactiveFormsModule, RouterLink, NgIf],
  template: `
    <div class="auth-page">
      <div class="auth-card">
        <div class="auth-logo">💊 PharmaGeo CM</div>
        <div class="shield-icon">🔐</div>
        <h1>Vérification en deux étapes</h1>
        <p class="auth-sub">
          Saisissez le code à 6 chiffres affiché dans votre application
          Google Authenticator.
        </p>

        <form [formGroup]="form" (ngSubmit)="submit()" novalidate>
          <div class="otp-container">
            <input
              formControlName="code"
              type="text"
              inputmode="numeric"
              pattern="[0-9A-Za-z]*"
              maxlength="8"
              placeholder="000000"
              class="otp-input"
              [class.is-error]="f('code')?.invalid && f('code')?.touched"
              autocomplete="one-time-code"
            />
            <span class="error-msg" *ngIf="f('code')?.invalid && f('code')?.touched">
              Code requis (6 chiffres ou 8 caractères pour code de secours)
            </span>
          </div>

          <button type="submit" class="btn-submit" [disabled]="form.invalid || loading()">
            {{ loading() ? 'Vérification…' : 'Confirmer' }}
          </button>
        </form>

        <div class="divider">ou</div>

        <p class="backup-hint">
          Vous avez perdu votre téléphone ?
          Utilisez l'un de vos
          <button class="link-btn" (click)="toggleBackup()">codes de secours</button>.
        </p>

        <div *ngIf="showBackup()" class="backup-info">
          <p>
            Les codes de secours font 8 caractères (ex: <code>A1B2C3D4</code>).
            Chaque code ne peut être utilisé qu'une seule fois.
          </p>
        </div>

        <p class="back">
          <a routerLink="/login">← Retour à la connexion</a>
        </p>
      </div>
    </div>
  `,
  styles: [`
    .auth-page {
      min-height: 100vh; display: flex; align-items: center; justify-content: center;
      background: var(--pg-background, #f0f4f8); padding: 1.5rem; font-family: 'Inter', sans-serif;
    }
    .auth-card {
      width: 100%; max-width: 400px; background: #fff; border-radius: 16px;
      padding: 2rem; box-shadow: 0 4px 24px rgba(0,0,0,.1); text-align: center;
    }
    .auth-logo { font-size: 1.4rem; font-weight: 800; color: #1e3a5f; margin-bottom: 0.5rem; }
    .shield-icon { font-size: 2.5rem; margin-bottom: 0.75rem; }
    h1 { font-size: 1.2rem; font-weight: 700; color: #1e3a5f; margin: 0 0 0.75rem; }
    .auth-sub { color: #64748b; font-size: 0.875rem; margin: 0 0 1.5rem; line-height: 1.6; }

    .otp-container { margin-bottom: 1.25rem; }
    .otp-input {
      width: 100%; height: 64px; text-align: center; font-size: 2rem;
      letter-spacing: 0.5rem; font-weight: 700; color: #1e3a5f;
      border: 2px solid #d1d5db; border-radius: 10px;
      padding: 0; outline: none; box-sizing: border-box;
      transition: border-color 0.2s;
    }
    .otp-input:focus { border-color: #1e3a5f; }
    .otp-input.is-error { border-color: #dc2626; }
    .error-msg { display: block; color: #dc2626; font-size: 0.8rem; margin-top: 0.4rem; }

    .btn-submit {
      width: 100%; min-height: 52px; background: #1e3a5f; color: #fff;
      border: none; border-radius: 10px; font-size: 0.95rem; font-weight: 700;
      cursor: pointer; transition: opacity 0.2s;
    }
    .btn-submit:disabled { opacity: 0.5; cursor: not-allowed; }
    .btn-submit:not(:disabled):hover { opacity: 0.85; }

    .divider {
      margin: 1.25rem 0; color: #94a3b8; font-size: 0.8rem;
      display: flex; align-items: center; gap: 0.75rem;
    }
    .divider::before, .divider::after {
      content: ''; flex: 1; height: 1px; background: #e2e8f0;
    }
    .backup-hint { font-size: 0.875rem; color: #64748b; margin: 0; }
    .link-btn {
      background: none; border: none; color: #2563eb; cursor: pointer;
      font-size: 0.875rem; text-decoration: underline; padding: 0;
    }
    .backup-info {
      background: #f0f9ff; border: 1px solid #bae6fd; border-radius: 8px;
      padding: 0.75rem 1rem; font-size: 0.8rem; color: #0369a1;
      margin-top: 0.75rem; text-align: left;
    }
    .backup-info code {
      background: #e0f2fe; padding: 0.1rem 0.35rem; border-radius: 4px;
      font-family: monospace; font-size: 0.85rem;
    }
    .back { margin-top: 1.5rem; }
    .back a { color: #2563eb; font-size: 0.875rem; text-decoration: none; }
  `]
})
export class TwoFactorComponent implements OnInit {
  private fb     = inject(FormBuilder);
  private api    = inject(ApiService);
  private auth   = inject(AuthService);
  private toast  = inject(ToastService);
  private route  = inject(ActivatedRoute);
  private router = inject(Router);

  loading    = signal(false);
  showBackup = signal(false);
  tempToken  = '';

  form = this.fb.group({
    code: ['', [Validators.required, Validators.minLength(6), Validators.maxLength(8)]]
  });

  f(n: string): AbstractControl | null { return this.form.get(n); }

  ngOnInit(): void {
    this.tempToken = this.route.snapshot.queryParams['temp_token'] || '';
    if (!this.tempToken) {
      // Pas de temp_token → rediriger vers login
      this.router.navigate(['/login']);
    }
  }

  toggleBackup(): void { this.showBackup.update(v => !v); }

  submit(): void {
    if (this.form.invalid || !this.tempToken) return;

    this.loading.set(true);
    const code = this.form.value.code?.trim() || '';

    this.api.post<any>('/auth/2fa/verify', {
      temp_token: this.tempToken,
      totp_code:  code,
    }).subscribe({
      next: res => {
        if (res.success && res.data) {
          // Stocker les tokens et utilisateur — même logique que le login normal
          localStorage.setItem('pharmageo_access',  res.data.access_token);
          localStorage.setItem('pharmageo_refresh', res.data.refresh_token);
          localStorage.setItem('pharmageo_user',    JSON.stringify(res.data.user));
          this.auth.currentUser.set(res.data.user);

          const role = res.data.user.role;
          const redirectMap: Record<string, string> = {
            super_admin: '/admin/dashboard',
            admin:       '/admin/dashboard',
            pharmacien:  '/pharmacien/dashboard',
            patient:     '/dashboard',
          };
          this.router.navigate([redirectMap[role] ?? '/dashboard']);
        }
        this.loading.set(false);
      },
      error: err => {
        this.toast.error(err.userMessage || 'Code invalide. Vérifiez votre application.');
        this.loading.set(false);
      }
    });
  }
}
