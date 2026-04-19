// Nathanael Ketsiam — PharmaGeo CM — profile.component.ts
import { Component, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { ReactiveFormsModule, FormBuilder, Validators } from '@angular/forms';
import { NgIf } from '@angular/common';
import { AuthService } from '../../core/services/auth.service';
import { ApiService } from '../../core/services/api.service';
import { ToastService } from '../../core/services/toast.service';
import { HeaderComponent } from '../../layout/header/header.component';
import { FooterComponent } from '../../layout/footer/footer.component';

@Component({
  selector: 'app-profile', standalone: true,
  imports: [RouterLink, ReactiveFormsModule, HeaderComponent, FooterComponent],
  template: `
    <app-header></app-header>
    <main class="profile-container">
      <h1>👤 Mon Profil</h1>

      <div class="profile-card">
        <div class="profile-avatar">{{ user?.first_name?.[0] }}{{ user?.last_name?.[0] }}</div>
        <div class="profile-info">
          <h2>{{ user?.first_name }} {{ user?.last_name }}</h2>
          <p>{{ user?.email }}</p>
          <span class="role-badge">{{ user?.role }}</span>
        </div>
      </div>

      <!-- Modifier le profil -->
      <div class="section-card">
        <h3>✏️ Modifier mes informations</h3>
        <form [formGroup]="profileForm" (ngSubmit)="updateProfile()">
          <div class="form-row">
            <div class="fg"><label>Prénom</label><input formControlName="first_name" /></div>
            <div class="fg"><label>Nom</label><input formControlName="last_name" /></div>
          </div>
          <div class="fg"><label>Téléphone</label><input formControlName="phone" placeholder="+237..." /></div>
          <button type="submit" class="btn" [disabled]="profileForm.invalid || savingProfile()">
            {{ savingProfile() ? 'Enregistrement...' : '💾 Sauvegarder' }}
          </button>
        </form>
      </div>

      <!-- Changer le mot de passe -->
      <div class="section-card">
        <h3>🔑 Changer le mot de passe</h3>
        <form [formGroup]="pwdForm" (ngSubmit)="changePassword()">
          <div class="fg"><label>Mot de passe actuel</label><input formControlName="current_password" type="password" /></div>
          <div class="fg"><label>Nouveau mot de passe</label><input formControlName="new_password" type="password" /></div>
          <button type="submit" class="btn" [disabled]="pwdForm.invalid || savingPwd()">
            {{ savingPwd() ? 'Modification...' : '🔐 Changer le mot de passe' }}
          </button>
        </form>
      </div>

      <!-- Lien vers activité -->
      <a routerLink="/profile/activity" class="activity-link">
        📋 Voir mon historique de connexions →
      </a>
    </main>
    <app-footer></app-footer>
  `,
  styles: [`
    .profile-container{max-width:700px;margin:0 auto;padding:2rem 1rem}
    h1{font-size:1.5rem;font-weight:700;margin:0 0 1.5rem}
    .profile-card{background:#fff;border-radius:12px;padding:1.25rem;display:flex;align-items:center;gap:1rem;box-shadow:0 1px 4px rgba(0,0,0,.08);margin-bottom:1.5rem}
    .profile-avatar{width:64px;height:64px;background:#2563eb;color:#fff;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:1.5rem;font-weight:700;flex-shrink:0}
    .profile-info h2{font-size:1.2rem;margin:0 0 .25rem}
    .profile-info p{color:#6b7280;margin:0 0 .5rem;font-size:.9rem}
    .role-badge{background:#dbeafe;color:#1d4ed8;padding:2px 10px;border-radius:9999px;font-size:.75rem;font-weight:600;text-transform:uppercase}
    .section-card{background:#fff;border-radius:12px;padding:1.25rem;box-shadow:0 1px 4px rgba(0,0,0,.08);margin-bottom:1.5rem}
    h3{font-size:1rem;font-weight:700;margin:0 0 1rem}
    .form-row{display:grid;grid-template-columns:1fr 1fr;gap:.75rem;@media(max-width:480px){grid-template-columns:1fr}}
    .fg{display:flex;flex-direction:column;gap:.4rem;margin-bottom:.875rem;label{font-weight:600;font-size:.875rem}
    input{height:48px;padding:0 .875rem;border:2px solid #d1d5db;border-radius:8px;font-size:1rem;outline:none;&:focus{border-color:#2563eb}}}
    .btn{min-height:48px;padding:0 1.25rem;background:#2563eb;color:#fff;border:none;border-radius:8px;font-size:.95rem;font-weight:600;cursor:pointer;&:disabled{opacity:.6}}
    .activity-link{display:flex;align-items:center;background:#eff6ff;color:#2563eb;padding:1rem 1.25rem;border-radius:10px;text-decoration:none;font-weight:600;&:hover{background:#dbeafe}}
  `]
})
export class ProfileComponent {
  private auth = inject(AuthService);
  private api = inject(ApiService);
  private toast = inject(ToastService);
  private fb = inject(FormBuilder);

  get user() { return this.auth.currentUser(); }
  savingProfile = signal(false);
  savingPwd = signal(false);

  profileForm = this.fb.group({
    first_name: [this.user?.first_name ?? '', Validators.required],
    last_name:  [this.user?.last_name ?? '', Validators.required],
    phone:      [this.user?.phone ?? '']
  });

  pwdForm = this.fb.group({
    current_password: ['', Validators.required],
    new_password:     ['', [Validators.required, Validators.minLength(8)]]
  });

  updateProfile(): void {
    if (this.profileForm.invalid) return;
    this.savingProfile.set(true);
    this.api.put('/users/me', this.profileForm.value).subscribe({
      next: res => { if (res.success) this.toast.success('Profil mis à jour !'); this.savingProfile.set(false); },
      error: err => { this.toast.error(err.userMessage); this.savingProfile.set(false); }
    });
  }

  changePassword(): void {
    if (this.pwdForm.invalid) return;
    this.savingPwd.set(true);
    this.api.post('/users/me/change-password', this.pwdForm.value).subscribe({
      next: res => {
        if (res.success) { this.toast.success('Mot de passe modifié !'); this.pwdForm.reset(); }
        else this.toast.error(res.message);
        this.savingPwd.set(false);
      },
      error: err => { this.toast.error(err.userMessage); this.savingPwd.set(false); }
    });
  }
}
