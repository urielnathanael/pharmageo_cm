// Nathanael Ketsiam — PharmaGeo CM — report-error.component.ts
import { Component, inject, signal } from '@angular/core';
import { ReactiveFormsModule, FormBuilder, Validators } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { NgIf } from '@angular/common';
import { ApiService } from '../../core/services/api.service';
import { ToastService } from '../../core/services/toast.service';
import { FooterComponent } from '../../layout/footer/footer.component';

@Component({
  selector: 'app-report-error', standalone: true,
  imports: [ReactiveFormsModule, RouterLink, NgIf, FooterComponent],
  template: `
    <div class="page-wrap">
      <nav class="top-nav"><a routerLink="/">← Accueil</a></nav>
      <main class="content">
        <h1>⚠️ Signaler une erreur</h1>
        <p class="sub">Vous avez constaté une information incorrecte (stock erroné, pharmacie fermée, prix incorrect) ? Signalez-le ici.</p>
        <form [formGroup]="form" (ngSubmit)="submit()" *ngIf="!sent()" class="report-form">
          <div class="fg"><label>Type d'erreur *</label>
            <select formControlName="error_type">
              <option value="stock">Stock incorrect</option>
              <option value="price">Prix incorrect</option>
              <option value="pharmacy">Pharmacie fermée / introuvable</option>
              <option value="other">Autre</option>
            </select>
          </div>
          <div class="fg"><label>Pharmacie concernée</label>
            <input formControlName="pharmacy_name" placeholder="Nom de la pharmacie" /></div>
          <div class="fg"><label>Description de l'erreur *</label>
            <textarea formControlName="description" rows="5" placeholder="Décrivez l'erreur constatée..."></textarea>
          </div>
          <div class="fg"><label>Votre email (pour vous recontacter)</label>
            <input formControlName="email" type="email" placeholder="votre@email.com" /></div>
          <button type="submit" class="btn-submit" [disabled]="form.invalid || loading()">
            {{ loading() ? 'Envoi...' : '📤 Envoyer le signalement' }}
          </button>
        </form>
        <div *ngIf="sent()" class="success">✅ Merci pour votre signalement. Notre équipe l'examinera dans les plus brefs délais.</div>
      </main>
      <app-footer></app-footer>
    </div>
  `,
  styles: [`
    .page-wrap{min-height:100vh}.top-nav{background:#1e3a5f;padding:1rem 1.5rem;a{color:#fff;text-decoration:none;font-size:.95rem}}
    .content{max-width:640px;margin:0 auto;padding:2rem 1.5rem}h1{font-size:1.5rem;font-weight:800;margin:0 0 .5rem}.sub{color:#6b7280;margin:0 0 1.5rem;font-size:.95rem}
    .report-form{display:flex;flex-direction:column;gap:1rem}
    .fg{display:flex;flex-direction:column;gap:.4rem;label{font-weight:600;font-size:.9rem}
    input,select,textarea{padding:.75rem 1rem;border:2px solid #d1d5db;border-radius:8px;font-size:1rem;outline:none;resize:vertical;&:focus{border-color:#2563eb}}}
    .btn-submit{min-height:52px;background:#2563eb;color:#fff;border:none;border-radius:10px;font-size:1rem;font-weight:700;cursor:pointer;&:disabled{opacity:.6}}
    .success{background:#dcfce7;color:#15803d;padding:1.5rem;border-radius:12px;font-size:1rem;text-align:center}
  `]
})
export class ReportErrorComponent {
  private fb = inject(FormBuilder); private api = inject(ApiService); private toast = inject(ToastService);
  loading = signal(false); sent = signal(false);
  form = this.fb.group({
    error_type: ['stock', Validators.required],
    pharmacy_name: [''],
    description: ['', Validators.required],
    email: ['', Validators.email]
  });
  submit(): void {
    if (this.form.invalid) return;
    this.loading.set(true);
    this.api.post('/reports/errors', this.form.value).subscribe({
      next: () => { this.sent.set(true); this.loading.set(false); },
      error: () => { this.sent.set(true); this.loading.set(false); }
    });
  }
}
