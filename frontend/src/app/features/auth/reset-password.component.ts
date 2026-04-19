// Nathanael Ketsiam — PharmaGeo CM — reset-password.component.ts
import { Component, inject, signal } from '@angular/core';
import { ReactiveFormsModule, FormBuilder, Validators } from '@angular/forms';
import { RouterLink, ActivatedRoute, Router } from '@angular/router';
import { NgIf } from '@angular/common';
import { ApiService } from '../../core/services/api.service';
import { ToastService } from '../../core/services/toast.service';

@Component({
  selector: 'app-reset-password', standalone: true, imports: [ReactiveFormsModule, RouterLink],
  template: `
    <div class="auth-page"><div class="auth-card">
      <div class="auth-logo">💊 PharmaGeo CM</div>
      <h1>Nouveau mot de passe</h1>
      <form [formGroup]="form" (ngSubmit)="submit()">
        <div class="fg"><label>Nouveau mot de passe (min. 8 caractères)</label>
          <input formControlName="password" type="password" placeholder="••••••••" /></div>
        <button type="submit" class="btn" [disabled]="form.invalid || loading()">{{ loading() ? 'Enregistrement...' : 'Changer le mot de passe' }}</button>
      </form>
      <p class="back"><a routerLink="/login">← Retour à la connexion</a></p>
    </div></div>`,
  styles: [`.auth-page{min-height:100vh;display:flex;align-items:center;justify-content:center;background:#f0f4f8;padding:1rem}.auth-card{background:#fff;border-radius:16px;padding:2rem;width:100%;max-width:400px;box-shadow:0 4px 24px rgba(0,0,0,.1)}.auth-logo{text-align:center;font-size:1.4rem;font-weight:800;color:#1e3a5f;margin-bottom:1rem}h1{text-align:center;font-size:1.2rem;margin:0 0 1.5rem}.fg{display:flex;flex-direction:column;gap:.4rem;margin-bottom:1rem;label{font-weight:600;font-size:.9rem}input{height:48px;padding:0 .875rem;border:2px solid #d1d5db;border-radius:8px;font-size:1rem;outline:none}}.btn{width:100%;min-height:52px;background:#2563eb;color:#fff;border:none;border-radius:10px;font-size:1rem;font-weight:700;cursor:pointer;&:disabled{opacity:.6}}.back{text-align:center;margin-top:1rem;a{color:#2563eb;font-size:.9rem}}`]
})
export class ResetPasswordComponent {
  private fb = inject(FormBuilder); private api = inject(ApiService);
  private route = inject(ActivatedRoute); private router = inject(Router); private toast = inject(ToastService);
  loading = signal(false);
  form = this.fb.group({ password: ['', [Validators.required, Validators.minLength(8)]] });
  submit(): void {
    if (this.form.invalid) return;
    const token = this.route.snapshot.params['token'];
    this.loading.set(true);
    this.api.post('/auth/reset-password', { token, password: this.form.value.password }).subscribe({
      next: () => { this.toast.success('Mot de passe modifié !'); this.router.navigate(['/login']); },
      error: err => { this.toast.error(err.userMessage); this.loading.set(false); }
    });
  }
}
