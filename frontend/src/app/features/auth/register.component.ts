// Nathanael Ketsiam — PharmaGeo CM — register.component.ts
import { Component, inject, signal } from '@angular/core';
import { ReactiveFormsModule, FormBuilder, Validators, AbstractControl } from '@angular/forms';
import { RouterLink, Router } from '@angular/router';
import { NgIf } from '@angular/common';
import { ApiService } from '../../core/services/api.service';
import { AuthService } from '../../core/services/auth.service';
import { ToastService } from '../../core/services/toast.service';

@Component({
  selector: 'app-register',
  standalone: true,
  imports: [ReactiveFormsModule, RouterLink, NgIf],
  template: `
    <div class="auth-page">
      <div class="auth-card">
        <div class="auth-logo">💊 PharmaGeo CM</div>
        <h1>Créer un compte</h1>
        <form [formGroup]="form" (ngSubmit)="submit()" novalidate>
          <div class="form-row">
            <div class="form-group">
              <label>Prénom *</label>
              <input formControlName="first_name" placeholder="Jean" />
              <span class="error-msg" *ngIf="f('first_name')?.invalid && f('first_name')?.touched">Requis</span>
            </div>
            <div class="form-group">
              <label>Nom *</label>
              <input formControlName="last_name" placeholder="Dupont" />
            </div>
          </div>
          <div class="form-group">
            <label>Email *</label>
            <input formControlName="email" type="email" placeholder="votre@email.com" />
            <span class="error-msg" *ngIf="f('email')?.hasError('email') && f('email')?.touched">Email invalide</span>
          </div>
          <div class="form-group">
            <label>Téléphone (+237XXXXXXXXX)</label>
            <input formControlName="phone" placeholder="+237612345678" />
          </div>
          <div class="form-group">
            <label>Rôle</label>
            <select formControlName="role">
              <option value="patient">Patient</option>
              <option value="pharmacien">Pharmacien</option>
            </select>
          </div>
          <div class="form-group">
            <label>Mot de passe *</label>
            <input formControlName="password" type="password" placeholder="Min. 8 caractères" />
            <span class="error-msg" *ngIf="f('password')?.hasError('minlength') && f('password')?.touched">Minimum 8 caractères</span>
          </div>
          <button type="submit" class="btn-submit" [disabled]="form.invalid || loading()">
            {{ loading() ? 'Création...' : 'Créer mon compte' }}
          </button>
        </form>
        <p class="auth-footer">Déjà inscrit ? <a routerLink="/login">Se connecter</a></p>
      </div>
    </div>
  `,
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
export class RegisterComponent {
  private fb = inject(FormBuilder);
  private api = inject(ApiService);
  private auth = inject(AuthService);
  private toast = inject(ToastService);
  private router = inject(Router);
  loading = signal(false);

  form = this.fb.group({
    first_name: ['', Validators.required],
    last_name:  ['', Validators.required],
    email:      ['', [Validators.required, Validators.email]],
    phone:      [''],
    role:       ['patient'],
    password:   ['', [Validators.required, Validators.minLength(8)]]
  });
  f(n: string) { return this.form.get(n); }

  submit(): void {
    if (this.form.invalid) { this.form.markAllAsTouched(); return; }
    this.loading.set(true);
    this.api.post<any>('/auth/register', this.form.value).subscribe({
      next: res => {
        if (res.success) { this.toast.success('Compte créé ! Connectez-vous.'); this.router.navigate(['/login']); }
        else this.toast.error(res.message);
        this.loading.set(false);
      },
      error: err => { this.toast.error(err.userMessage); this.loading.set(false); }
    });
  }
}
