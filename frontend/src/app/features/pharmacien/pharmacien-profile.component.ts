// Nathanael Ketsiam — PharmaGeo CM — pharmacien-profile.component.ts
import { Component, OnInit, signal, inject } from '@angular/core';
import { ReactiveFormsModule, FormBuilder, Validators } from '@angular/forms';
import { NgIf } from '@angular/common';
import { ApiService } from '../../core/services/api.service';
import { ToastService } from '../../core/services/toast.service';
import { HeaderComponent } from '../../layout/header/header.component';
import { FooterComponent } from '../../layout/footer/footer.component';

@Component({
  selector: 'app-pharmacien-profile', standalone: true,
  imports: [ReactiveFormsModule, NgIf, HeaderComponent, FooterComponent],
  template: `
    <app-header></app-header>
    <main class="page-container">
      <h1>🏥 Profil de ma pharmacie</h1>
      <div class="section-card">
        <h3>Informations de la pharmacie</h3>
        <form [formGroup]="form" (ngSubmit)="save()">
          <div class="fg"><label>Nom de la pharmacie *</label><input formControlName="name" /></div>
          <div class="fg"><label>Adresse *</label><input formControlName="address" /></div>
          <div class="form-row">
            <div class="fg"><label>Ville *</label><input formControlName="city" /></div>
            <div class="fg"><label>Quartier</label><input formControlName="quarter" /></div>
          </div>
          <div class="form-row">
            <div class="fg"><label>Téléphone *</label><input formControlName="phone" placeholder="+237..." /></div>
            <div class="fg"><label>WhatsApp</label><input formControlName="whatsapp" placeholder="+237..." /></div>
          </div>
          <button type="submit" class="btn" [disabled]="form.invalid || saving()">{{ saving() ? 'Enregistrement...' : '💾 Sauvegarder' }}</button>
        </form>
      </div>
      <div class="section-card">
        <h3>📄 Licence d'exploitation</h3>
        <p class="info-text">Uploadez votre licence pour accélérer la vérification de votre pharmacie.</p>
        <input type="file" accept=".pdf,.jpg,.png" (change)="uploadLicence($event)" class="file-input" />
        <div class="verification-status" *ngIf="isVerified()">✅ Pharmacie vérifiée</div>
        <div class="verification-pending" *ngIf="!isVerified()">⏳ En attente de vérification</div>
      </div>
    </main>
    <app-footer></app-footer>
  `,
  styles: [`.page-container{max-width:700px;margin:0 auto;padding:1.5rem 1rem}h1{font-size:1.4rem;font-weight:700;margin:0 0 1.5rem}.section-card{background:#fff;border-radius:12px;padding:1.5rem;box-shadow:0 1px 4px rgba(0,0,0,.08);margin-bottom:1.5rem;h3{font-size:1rem;font-weight:700;margin:0 0 1rem}}.form-row{display:grid;grid-template-columns:1fr 1fr;gap:.75rem;@media(max-width:480px){grid-template-columns:1fr}}.fg{display:flex;flex-direction:column;gap:.4rem;margin-bottom:.875rem;label{font-weight:600;font-size:.875rem}input{height:48px;padding:0 .875rem;border:2px solid #d1d5db;border-radius:8px;font-size:1rem;outline:none;&:focus{border-color:#2563eb}}}.btn{min-height:48px;padding:0 1.25rem;background:#2563eb;color:#fff;border:none;border-radius:8px;font-size:.95rem;font-weight:600;cursor:pointer;&:disabled{opacity:.6}}.info-text{color:#6b7280;font-size:.9rem;margin:0 0 1rem}.file-input{display:block;margin-bottom:1rem}.verification-status{background:#dcfce7;color:#15803d;padding:.75rem 1rem;border-radius:8px;font-weight:600}.verification-pending{background:#fef3c7;color:#92400e;padding:.75rem 1rem;border-radius:8px;font-weight:600}`]
})
export class PharmacienProfileComponent implements OnInit {
  private api = inject(ApiService); private toast = inject(ToastService); private fb = inject(FormBuilder);
  saving = signal(false); isVerified = signal(false);
  form = this.fb.group({
    name: ['', Validators.required], address: ['', Validators.required],
    city: ['', Validators.required], quarter: [''],
    phone: ['', Validators.required], whatsapp: ['']
  });
  ngOnInit(): void {
    this.api.get<any>('/pharmacien/my-pharmacy').subscribe({
      next: res => { if (res.success) { this.form.patchValue(res.data); this.isVerified.set(res.data.is_verified); } }
    });
  }
  save(): void {
    if (this.form.invalid) return; this.saving.set(true);
    this.api.put('/pharmacien/my-pharmacy', this.form.value).subscribe({
      next: res => { if (res.success) this.toast.success('Profil mis à jour !'); this.saving.set(false); },
      error: err => { this.toast.error(err.userMessage); this.saving.set(false); }
    });
  }
  uploadLicence(e: Event): void {
    const f = (e.target as HTMLInputElement).files?.[0]; if (!f) return;
    const fd = new FormData(); fd.append('licence', f);
    this.api.post('/pharmacien/upload-licence', fd).subscribe({
      next: () => this.toast.success('Licence uploadée ! Vérification en cours.'),
      error: err => this.toast.error(err.userMessage)
    });
  }
}
