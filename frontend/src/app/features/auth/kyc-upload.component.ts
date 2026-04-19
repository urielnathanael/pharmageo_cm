// ============================================================
// PharmaGeo CM — Upload pièce d'identité (KYC patient)
// Fichier    : frontend/src/app/features/auth/kyc-upload.component.ts
// Auteur     : Nathanael Ketsiam
// Version    : 1.0 | Avril 2026
// Description: Formulaire d'upload de pièce d'identité pour le KYC.
//              Appelle POST /api/v1/kyc/upload (multipart/form-data)
//              GET  /api/v1/kyc/status pour afficher le statut actuel
// RÈGLE 8 : Document supprimé dans les 48h après validation admin
// ============================================================

import { Component, OnInit, inject, signal } from '@angular/core';
import { ReactiveFormsModule, FormBuilder, Validators } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { NgIf } from '@angular/common';
import { ApiService } from '../../core/services/api.service';
import { environment } from '../../../environments/environment';
import { ToastService } from '../../core/services/toast.service';

type KycStatut = 'loading' | 'non_soumis' | 'en_attente' | 'valide' | 'rejete' | 'uploading';

@Component({
  selector: 'app-kyc-upload',
  standalone: true,
  imports: [ReactiveFormsModule, RouterLink, NgIf],
  template: `
    <div class="pg-page">
      <div class="page-header">
        <h1>Vérification d'identité (KYC)</h1>
        <p class="sub">
          Pour accéder à toutes les fonctionnalités, nous devons vérifier votre identité.
          Votre document sera supprimé après validation (RGPD).
        </p>
      </div>

      <!-- Chargement du statut -->
      <div *ngIf="statut() === 'loading'" class="state-card center">
        <div class="spinner"></div>
        <p>Chargement de votre statut…</p>
      </div>

      <!-- KYC validé -->
      <div *ngIf="statut() === 'valide'" class="state-card success-card">
        <div class="icon-circle green-circle">✓</div>
        <h2>Identité vérifiée</h2>
        <p>Votre identité a été validée. Vous avez accès à toutes les fonctionnalités.</p>
        <a routerLink="/dashboard" class="btn-primary">Aller au tableau de bord</a>
      </div>

      <!-- KYC en attente -->
      <div *ngIf="statut() === 'en_attente'" class="state-card pending-card">
        <div class="icon-circle amber-circle">⏳</div>
        <h2>Dossier en cours d'examen</h2>
        <p>Votre dossier a été soumis et est en cours de vérification (24-48h ouvrées).</p>
        <p class="hint">Vous recevrez une notification une fois l'examen terminé.</p>
      </div>

      <!-- KYC rejeté -->
      <div *ngIf="statut() === 'rejete'" class="state-card error-card">
        <div class="icon-circle red-circle">✕</div>
        <h2>Dossier rejeté</h2>
        <p *ngIf="remarques()"><strong>Motif :</strong> {{ remarques() }}</p>
        <p>Vous pouvez soumettre un nouveau document.</p>
      </div>

      <!-- Formulaire upload (non soumis ou rejeté) -->
      <div *ngIf="statut() === 'non_soumis' || statut() === 'rejete' || statut() === 'uploading'"
           class="form-card">
        <h2>{{ statut() === 'rejete' ? 'Nouveau document' : 'Soumettre votre pièce d\'identité' }}</h2>

        <div class="info-banner">
          <strong>Documents acceptés :</strong> CNI recto-verso, Passeport, Titre de séjour.
          Format : JPG, PNG ou PDF. Taille max : 5 Mo.
          Le document sera <strong>supprimé</strong> après validation (48h max).
        </div>

        <form [formGroup]="form" (ngSubmit)="submit()" novalidate>
          <!-- Type de pièce -->
          <div class="fg">
            <label>Type de pièce *</label>
            <select formControlName="type_piece">
              <option value="cni">Carte Nationale d'Identité</option>
              <option value="passeport">Passeport</option>
              <option value="sejour">Titre de séjour</option>
            </select>
          </div>

          <!-- Numéro de pièce -->
          <div class="fg">
            <label>Numéro de la pièce *</label>
            <input formControlName="numero_piece" placeholder="ex. 1234567890" />
            <span class="hint-text">Le numéro sera haché immédiatement — jamais stocké en clair.</span>
          </div>

          <!-- Nom et prénom (tel que sur la pièce) -->
          <div class="form-row">
            <div class="fg">
              <label>Nom (sur la pièce) *</label>
              <input formControlName="nom_piece" placeholder="Nom officiel" />
            </div>
            <div class="fg">
              <label>Prénom (sur la pièce) *</label>
              <input formControlName="prenom_piece" placeholder="Prénom officiel" />
            </div>
          </div>

          <!-- Date de naissance -->
          <div class="fg">
            <label>Date de naissance *</label>
            <input formControlName="date_naissance" type="date" max="{{ maxDate }}" />
            <span class="hint-text">Vous devez avoir au moins 18 ans.</span>
          </div>

          <!-- Upload fichier -->
          <div class="fg">
            <label>Document *</label>
            <div class="upload-zone" [class.has-file]="selectedFile()" (click)="fileInput.click()">
              <input
                #fileInput type="file"
                accept=".jpg,.jpeg,.png,.pdf"
                style="display:none"
                (change)="onFileChange($event)"
              />
              <div *ngIf="!selectedFile()" class="upload-placeholder">
                <span class="upload-icon">📎</span>
                <span>Cliquez pour sélectionner un document</span>
                <span class="hint-text">JPG, PNG ou PDF — max 5 Mo</span>
              </div>
              <div *ngIf="selectedFile()" class="file-selected">
                <span class="file-icon">📄</span>
                <span>{{ selectedFile()!.name }}</span>
                <span class="file-size">({{ formatSize(selectedFile()!.size) }})</span>
              </div>
            </div>
            <span class="error-msg" *ngIf="fileError()">{{ fileError() }}</span>
          </div>

          <button
            type="submit"
            class="btn-primary"
            [disabled]="form.invalid || !selectedFile() || statut() === 'uploading'"
          >
            {{ statut() === 'uploading' ? 'Envoi en cours…' : 'Soumettre mon dossier' }}
          </button>
        </form>
      </div>

      <p class="back"><a routerLink="/profile">← Retour au profil</a></p>
    </div>
  `,
  styles: [`
    .pg-page { max-width: 640px; margin: 2rem auto; padding: 0 1rem; font-family: 'Inter', sans-serif; }
    .page-header { margin-bottom: 1.5rem; }
    h1 { font-size: 1.4rem; font-weight: 700; color: #1e3a5f; margin: 0 0 0.5rem; }
    h2 { font-size: 1.1rem; font-weight: 700; color: #1e3a5f; margin: 0 0 0.75rem; }
    .sub { color: #64748b; font-size: 0.875rem; margin: 0; line-height: 1.6; }

    /* State cards */
    .state-card {
      background: #fff; border: 1px solid #e2e8f0; border-radius: 12px;
      padding: 2rem; text-align: center; margin-bottom: 1.5rem;
    }
    .center { display: flex; flex-direction: column; align-items: center; gap: 1rem; }
    .success-card { border-color: #86efac; background: #f0fdf4; }
    .pending-card { border-color: #fde68a; background: #fffbeb; }
    .error-card   { border-color: #fca5a5; background: #fef2f2; }

    .icon-circle {
      width: 60px; height: 60px; border-radius: 50%; display: flex;
      align-items: center; justify-content: center; font-size: 1.5rem;
      margin: 0 auto 1rem;
    }
    .green-circle { background: #dcfce7; color: #16a34a; }
    .amber-circle { background: #fef3c7; color: #d97706; }
    .red-circle   { background: #fee2e2; color: #dc2626; }

    /* Form card */
    .form-card {
      background: #fff; border: 1px solid #e2e8f0; border-radius: 12px;
      padding: 1.5rem; margin-bottom: 1.5rem;
    }
    .info-banner {
      background: #eff6ff; border: 1px solid #bfdbfe; border-radius: 8px;
      padding: 0.875rem 1rem; font-size: 0.8rem; color: #1d4ed8;
      margin-bottom: 1.25rem; line-height: 1.6;
    }

    .form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
    @media(max-width: 480px) { .form-row { grid-template-columns: 1fr; } }
    .fg { display: flex; flex-direction: column; gap: 0.35rem; margin-bottom: 1rem; }
    .fg label { font-size: 0.8rem; font-weight: 600; color: #475569; text-transform: uppercase; }
    .fg input, .fg select {
      height: 44px; padding: 0 0.875rem; border: 1px solid #d1d5db;
      border-radius: 8px; font-size: 0.9rem; outline: none;
      transition: border-color 0.2s;
    }
    .fg input:focus, .fg select:focus { border-color: #1e3a5f; }
    .hint-text { font-size: 0.75rem; color: #94a3b8; }

    /* Upload zone */
    .upload-zone {
      border: 2px dashed #d1d5db; border-radius: 10px; padding: 1.5rem;
      cursor: pointer; transition: border-color 0.2s, background 0.2s;
    }
    .upload-zone:hover { border-color: #1e3a5f; background: #f8fafc; }
    .upload-zone.has-file { border-color: #16a34a; background: #f0fdf4; }
    .upload-placeholder { display: flex; flex-direction: column; align-items: center; gap: 0.4rem; color: #64748b; }
    .upload-icon { font-size: 2rem; }
    .file-selected { display: flex; align-items: center; gap: 0.5rem; color: #16a34a; font-weight: 600; }
    .file-icon { font-size: 1.5rem; }
    .file-size { font-size: 0.8rem; color: #64748b; font-weight: 400; }

    .error-msg { font-size: 0.8rem; color: #dc2626; }

    /* Boutons */
    .btn-primary {
      display: block; width: 100%; min-height: 48px;
      background: #1e3a5f; color: #fff; border: none;
      border-radius: 10px; font-size: 0.95rem; font-weight: 700;
      cursor: pointer; text-align: center; margin-top: 0.5rem;
      transition: opacity 0.2s;
    }
    .btn-primary:disabled { opacity: 0.5; cursor: not-allowed; }
    .btn-primary:not(:disabled):hover { opacity: 0.85; }

    .spinner {
      width: 36px; height: 36px; border: 3px solid #e2e8f0;
      border-top-color: #1e3a5f; border-radius: 50%;
      animation: spin 0.8s linear infinite;
    }
    @keyframes spin { to { transform: rotate(360deg); } }

    .hint { font-size: 0.8rem; color: #94a3b8; }
    .back { text-align: center; margin-top: 1rem; }
    .back a { color: #2563eb; font-size: 0.875rem; text-decoration: none; }
  `]
})
export class KycUploadComponent implements OnInit {
  private api   = inject(ApiService);
  private toast = inject(ToastService);
  private fb    = inject(FormBuilder);

  statut       = signal<KycStatut>('loading');
  remarques    = signal<string | null>(null);
  selectedFile = signal<File | null>(null);
  fileError    = signal<string | null>(null);

  maxDate = new Date(
    new Date().setFullYear(new Date().getFullYear() - 18)
  ).toISOString().split('T')[0];

  form = this.fb.group({
    type_piece:     ['cni',    Validators.required],
    numero_piece:   ['',       [Validators.required, Validators.minLength(5)]],
    nom_piece:      ['',       [Validators.required, Validators.minLength(2)]],
    prenom_piece:   ['',       [Validators.required, Validators.minLength(2)]],
    date_naissance: ['',       Validators.required],
  });

  ngOnInit(): void {
    this.api.get<any>('/kyc/status').subscribe({
      next: res => {
        if (res.success) {
          this.statut.set(res.data.statut as KycStatut);
          this.remarques.set(res.data.remarques || null);
        }
      },
      error: () => this.statut.set('non_soumis')
    });
  }

  onFileChange(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file  = input.files?.[0];
    this.fileError.set(null);

    if (!file) return;

    const allowed = ['.jpg', '.jpeg', '.png', '.pdf'];
    const ext = '.' + file.name.split('.').pop()?.toLowerCase();
    if (!allowed.includes(ext)) {
      this.fileError.set('Format non accepté. Utilisez JPG, PNG ou PDF.');
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      this.fileError.set('Fichier trop volumineux. Maximum 5 Mo.');
      return;
    }
    this.selectedFile.set(file);
  }

  formatSize(bytes: number): string {
    return bytes > 1024 * 1024
      ? (bytes / (1024 * 1024)).toFixed(1) + ' Mo'
      : (bytes / 1024).toFixed(0) + ' Ko';
  }

  submit(): void {
    if (this.form.invalid || !this.selectedFile()) return;

    this.statut.set('uploading');
    const v = this.form.value;

    const formData = new FormData();
    formData.append('type_piece',     v.type_piece!);
    formData.append('numero_piece',   v.numero_piece!);
    formData.append('nom_piece',      v.nom_piece!);
    formData.append('prenom_piece',   v.prenom_piece!);
    formData.append('date_naissance', v.date_naissance!);
    formData.append('fichier',        this.selectedFile()!);

    // Utiliser HttpClient directement pour le multipart
    const token = localStorage.getItem('pharmageo_access');
    fetch(`${environment.apiUrl}/kyc/upload`, {
        method:  'POST',
        headers: { Authorization: `Bearer ${token}` },
        body:    formData,
      })
        .then(r => r.json())
        .then(res => {
          if (res.success) {
            this.toast.success('Dossier soumis avec succès !');
            this.statut.set('en_attente');
          } else {
            this.toast.error(res.detail || res.message || 'Erreur lors de l\'envoi.');
            this.statut.set('non_soumis');
          }
        })
        .catch(() => {
          this.toast.error('Erreur réseau. Vérifiez votre connexion.');
          this.statut.set('non_soumis');
        });
  }
}
