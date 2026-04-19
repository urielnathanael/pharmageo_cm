// Nathanael Ketsiam — PharmaGeo CM — forgot-password.component.ts
import { Component, inject, signal } from '@angular/core';
import { ReactiveFormsModule, FormBuilder, Validators } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { NgIf } from '@angular/common';
import { ApiService } from '../../core/services/api.service';
import { ToastService } from '../../core/services/toast.service';

@Component({
  selector: 'app-forgot-password', standalone: true,
  imports: [ReactiveFormsModule, RouterLink, NgIf],
  template: `
    <div class="auth-page">
      <div class="auth-card">
        <div class="auth-logo">💊 PharmaGeo CM</div>
        <h1>Mot de passe oublié</h1>
        <p class="sub">Entrez votre email pour recevoir un lien de réinitialisation.</p>
        <form [formGroup]="form" (ngSubmit)="submit()" *ngIf="!sent()">
          <div class="fg"><label>Email</label><input formControlName="email" type="email" placeholder="votre@email.com" /></div>
          <button type="submit" class="btn" [disabled]="form.invalid || loading()">{{ loading() ? 'Envoi...' : 'Envoyer le lien' }}</button>
        </form>
        <div *ngIf="sent()" class="success-msg">✅ Si cet email existe, un lien vous a été envoyé. Vérifiez votre boîte mail.</div>
        <p class="back"><a routerLink="/login">← Retour à la connexion</a></p>
      </div>
    </div>`,
  styles: [`
    .auth-page { min-height: 100vh; display: flex; flex-direction: column; align-items: center; justify-content: center; background: var(--pg-background); padding: 1.5rem; gap: 1.5rem; font-family: 'Inter', sans-serif; }
    .auth-brand { text-align: center; display: flex; flex-direction: column; align-items: center; gap: 0.25rem; }
    .auth-brand-icon { font-size: 2.5rem; color: var(--pg-primary); margin-bottom: 0.25rem; }
    .auth-brand-name { font-size: 1.5rem; font-weight: 700; color: var(--pg-primary-container); letter-spacing: -0.02em; margin: 0; }
    .auth-brand-name span { color: var(--pg-on-surface-muted); font-weight: 400; }
    .auth-brand-tagline { font-size: 0.8125rem; color: var(--pg-on-surface-muted); margin: 0; }
    .auth-card { width: 100%; max-width: 480px; background: var(--pg-glass-bg); backdrop-filter: var(--pg-glass-blur); -webkit-backdrop-filter: var(--pg-glass-blur); border: var(--pg-glass-border); border-radius: var(--pg-radius-lg); box-shadow: var(--pg-shadow-md); padding: 2rem; }
    h1 { text-align: center; font-size: 1.3rem; font-weight: 600; color: var(--pg-on-surface); margin: 0 0 1.5rem; }
    .auth-sub, .sub { text-align: center; color: var(--pg-on-surface-muted); font-size: 0.875rem; margin: 0 0 1.5rem; }
    .form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 0.75rem; }
    @media (max-width: 480px) { .form-row { grid-template-columns: 1fr; } }
    .form-group, .fg { display: flex; flex-direction: column; gap: 0.5rem; margin-bottom: 1.25rem; }
    .form-group label, .fg label { font-size: 0.8125rem; font-weight: 500; color: var(--pg-on-surface-muted); letter-spacing: 0.03em; text-transform: uppercase; }
    .form-group input, .form-group select, .fg input { min-height: 52px; padding: 0 1rem; background: var(--pg-surface-container); border: none; border-bottom: 2px solid var(--pg-outline-variant); border-radius: 4px 4px 0 0; color: var(--pg-on-surface); font-size: 1rem; font-family: 'Inter', sans-serif; outline: none; transition: border-color 0.2s, box-shadow 0.2s; }
    .form-group input::placeholder, .fg input::placeholder { color: var(--pg-on-surface-muted); }
    .form-group input:focus, .fg input:focus { border-bottom-color: var(--pg-secondary); box-shadow: 0 2px 0 0 var(--pg-secondary); }
    .form-group input.is-error { border-bottom-color: var(--pg-error); }
    .error-msg { color: var(--pg-error); font-size: 0.8125rem; }
    .auth-options { display: flex; justify-content: flex-end; margin-bottom: 1.25rem; }
    .auth-options a { font-size: 0.8125rem; color: var(--pg-secondary); transition: opacity 0.15s; }
    .auth-options a:hover { opacity: 0.8; }
    .btn, .btn-submit { width: 100%; min-height: 52px; background: linear-gradient(135deg, var(--pg-primary) 0%, var(--pg-primary-container) 100%); color: var(--pg-on-primary-container); border: none; border-radius: var(--pg-radius-full); font-size: 0.9375rem; font-weight: 700; font-family: 'Inter', sans-serif; cursor: pointer; display: flex; align-items: center; justify-content: center; gap: 0.5rem; transition: opacity 0.2s, transform 0.2s; margin-top: 0.5rem; }
    .btn:disabled, .btn-submit:disabled { opacity: 0.5; cursor: not-allowed; }
    .btn:not(:disabled):hover, .btn-submit:not(:disabled):hover { opacity: 0.9; }
    .auth-footer, .auth-footer-link { text-align: center; margin-top: 1.5rem; font-size: 0.875rem; color: var(--pg-on-surface-muted); }
    .auth-footer a, .auth-footer-link a { color: var(--pg-primary); font-weight: 600; }
    .back { text-align: center; margin-top: 1rem; }
    .back a { color: var(--pg-secondary); font-size: 0.875rem; }
    .success-msg { background: rgba(66, 229, 176, 0.1); border: 1px solid rgba(66, 229, 176, 0.25); color: var(--pg-primary); padding: 1rem; border-radius: var(--pg-radius-md); text-align: center; font-size: 0.9rem; }
`]
})
export class ForgotPasswordComponent {
  private fb = inject(FormBuilder); private api = inject(ApiService); private toast = inject(ToastService);
  loading = signal(false); sent = signal(false);
  form = this.fb.group({ email: ['', [Validators.required, Validators.email]] });
  submit(): void {
    if (this.form.invalid) return;
    this.loading.set(true);
    this.api.post('/auth/forgot-password', this.form.value).subscribe({
      next: () => { this.sent.set(true); this.loading.set(false); },
      error: () => { this.sent.set(true); this.loading.set(false); }
    });
  }
}
