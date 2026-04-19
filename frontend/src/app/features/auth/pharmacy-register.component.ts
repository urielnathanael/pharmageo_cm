// PharmaGeo CM — Inscription pharmacie partenaire
import { Component, inject, signal } from '@angular/core';
import { Router, RouterLink } from '@angular/router';
import { NgIf } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ApiService } from '../../core/services/api.service';
import { ToastService } from '../../core/services/toast.service';
import { FooterComponent } from '../../layout/footer/footer.component';

@Component({
  selector: 'app-pharmacy-register',
  standalone: true,
  imports: [RouterLink, NgIf, FormsModule, FooterComponent],
  template: `
    <div class="pharmacy-register-page">
      <nav class="nav">
        <span class="nav-logo">💊 PharmaGeo CM</span>
        <a routerLink="/login" class="btn-back">← Connexion</a>
      </nav>

      <main class="container">
        <div class="register-card">
          <div class="header">
            <h1>🏥 Devenir pharmacie partenaire</h1>
            <p>Rejoignez PharmaGeo CM et touchez des milliers de patients au Cameroun</p>
          </div>

          <!-- Step 1: Pharmacy Info -->
          <div *ngIf="step() === 1" class="form-section">
            <h2>📋 Informations de la pharmacie</h2>
            
            <div class="form-group">
              <label>Nom de la pharmacie *</label>
              <input type="text" [(ngModel)]="form.name" placeholder="Ex: Pharmacie du Centre" />
            </div>

            <div class="form-group">
              <label>Adresse complète *</label>
              <textarea [(ngModel)]="form.address" rows="3" 
                placeholder="Ex: Carrefour Nlongkak, Yaoundé"></textarea>
            </div>

            <div class="form-row">
              <div class="form-group">
                <label>Latitude *</label>
                <input type="number" [(ngModel)]="form.latitude" step="0.00000001" 
                  placeholder="3.8480" />
                <small>Bornes Cameroun: 1.6 à 13.1</small>
              </div>
              <div class="form-group">
                <label>Longitude *</label>
                <input type="number" [(ngModel)]="form.longitude" step="0.00000001" 
                  placeholder="11.5021" />
                <small>Bornes Cameroun: 8.4 à 16.2</small>
              </div>
            </div>

            <div class="form-row">
              <div class="form-group">
                <label>Téléphone *</label>
                <input type="tel" [(ngModel)]="form.phone" placeholder="+237699000000" />
              </div>
              <div class="form-group">
                <label>WhatsApp (optionnel)</label>
                <input type="tel" [(ngModel)]="form.whatsapp_number" placeholder="+237699000000" />
              </div>
            </div>

            <div class="form-group">
              <label>Numéro de licence (optionnel)</label>
              <input type="text" [(ngModel)]="form.licence_number" placeholder="Ex: LIC-2024-001" />
            </div>

            <button class="btn btn-primary" (click)="nextStep()">
              Continuer →
            </button>
          </div>

          <!-- Step 2: Owner Info -->
          <div *ngIf="step() === 2" class="form-section">
            <h2>👤 Informations du propriétaire</h2>
            
            <div class="form-row">
              <div class="form-group">
                <label>Prénom *</label>
                <input type="text" [(ngModel)]="form.owner_first_name" placeholder="Jean" />
              </div>
              <div class="form-group">
                <label>Nom *</label>
                <input type="text" [(ngModel)]="form.owner_last_name" placeholder="Dupont" />
              </div>
            </div>

            <div class="form-group">
              <label>Email *</label>
              <input type="email" [(ngModel)]="form.owner_email" placeholder="pharmacie@example.cm" />
            </div>

            <div class="form-group">
              <label>Mot de passe *</label>
              <input type="password" [(ngModel)]="form.owner_password" 
                placeholder="Minimum 8 caractères" />
              <small>Au moins 8 caractères</small>
            </div>

            <div class="form-group">
              <label>Document de licence (PDF, JPEG, PNG - max 5MB)</label>
              <input type="file" (change)="onFileSelected($event)" 
                accept=".pdf,.jpg,.jpeg,.png" />
              <small *ngIf="selectedFile()">Fichier sélectionné: {{ selectedFile()?.name }}</small>
            </div>

            <div class="actions">
              <button class="btn btn-secondary" (click)="prevStep()">← Retour</button>
              <button class="btn btn-primary" (click)="submit()" [disabled]="loading()">
                {{ loading() ? 'Envoi en cours...' : 'Envoyer ma demande' }}
              </button>
            </div>
          </div>

          <!-- Step 3: Success -->
          <div *ngIf="step() === 3" class="success-section">
            <div class="success-icon">✅</div>
            <h2>Demande envoyée avec succès !</h2>
            <p>
              Votre demande d'inscription a été enregistrée. Notre équipe vérifiera votre pharmacie 
              sous 24-48 heures. Vous recevrez un email de confirmation.
            </p>
            <div class="next-steps">
              <h3>Prochaines étapes :</h3>
              <ol>
                <li>Vérification de votre licence par notre équipe</li>
                <li>Activation de votre compte pharmacien</li>
                <li>Accès à votre dashboard pour gérer vos stocks</li>
                <li>Intégration API pour synchronisation automatique (optionnel)</li>
              </ol>
            </div>
            <button class="btn btn-primary" routerLink="/">
              Retour à l'accueil
            </button>
          </div>
        </div>

        <!-- Info Box -->
        <div class="info-box">
          <h3>💡 Pourquoi rejoindre PharmaGeo CM ?</h3>
          <ul>
            <li>📈 <strong>Visibilité accrue</strong> — Des milliers de patients vous trouvent facilement</li>
            <li>⚡ <strong>Stocks en temps réel</strong> — Synchronisation automatique via API</li>
            <li>📱 <strong>Dashboard intuitif</strong> — Gérez vos stocks depuis votre téléphone</li>
            <li>🔔 <strong>Alertes intelligentes</strong> — Notifiez les patients en cas de rupture</li>
            <li>🎯 <strong>Ciblage géographique</strong> — Patients proches de votre pharmacie</li>
          </ul>
        </div>
      </main>

      <app-footer></app-footer>
    </div>
  `,
  styles: [`
    .pharmacy-register-page { min-height: 100vh; background: #f9fafb; }
    .nav { background: #1e3a5f; padding: 1rem 1.5rem; display: flex; align-items: center; justify-content: space-between; }
    .nav-logo { color: #fff; font-size: 1.2rem; font-weight: 800; }
    .btn-back { color: rgba(255,255,255,0.85); text-decoration: none; padding: 0.5rem 1rem; border-radius: 8px; font-size: 0.9rem; }
    .container { max-width: 800px; margin: 2rem auto; padding: 0 1rem; }
    .register-card { background: #fff; border-radius: 12px; padding: 2rem; box-shadow: 0 2px 8px rgba(0,0,0,0.1); margin-bottom: 2rem; }
    .header { text-align: center; margin-bottom: 2rem; }
    .header h1 { font-size: 1.75rem; font-weight: 700; margin: 0 0 0.5rem; color: #1e3a5f; }
    .header p { color: #6b7280; margin: 0; }
    .form-section h2 { font-size: 1.25rem; font-weight: 600; margin: 0 0 1.5rem; color: #1e3a5f; }
    .form-group { margin-bottom: 1.25rem; }
    .form-group label { display: block; font-weight: 500; margin-bottom: 0.5rem; color: #374151; font-size: 0.9rem; }
    .form-group input, .form-group textarea { width: 100%; padding: 0.75rem; border: 1px solid #d1d5db; border-radius: 8px; font-size: 1rem; outline: none; }
    .form-group input:focus, .form-group textarea:focus { border-color: #2563eb; box-shadow: 0 0 0 3px rgba(37,99,235,0.1); }
    .form-group small { display: block; margin-top: 0.25rem; color: #6b7280; font-size: 0.8rem; }
    .form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
    .btn { min-height: 48px; padding: 0 1.5rem; border-radius: 8px; border: none; cursor: pointer; font-size: 1rem; font-weight: 600; display: inline-flex; align-items: center; justify-content: center; }
    .btn-primary { background: #2563eb; color: #fff; }
    .btn-primary:hover { background: #1d4ed8; }
    .btn-primary:disabled { opacity: 0.5; cursor: not-allowed; }
    .btn-secondary { background: #f3f4f6; color: #374151; border: 1px solid #d1d5db; }
    .btn-secondary:hover { background: #e5e7eb; }
    .actions { display: flex; gap: 1rem; margin-top: 1.5rem; }
    .success-section { text-align: center; padding: 2rem; }
    .success-icon { font-size: 4rem; margin-bottom: 1rem; }
    .success-section h2 { font-size: 1.5rem; font-weight: 700; margin: 0 0 1rem; color: #1e3a5f; }
    .success-section p { color: #6b7280; margin-bottom: 2rem; }
    .next-steps { text-align: left; background: #f9fafb; padding: 1.5rem; border-radius: 8px; margin-bottom: 2rem; }
    .next-steps h3 { font-size: 1.1rem; font-weight: 600; margin: 0 0 1rem; }
    .next-steps ol { margin: 0; padding-left: 1.5rem; }
    .next-steps li { margin-bottom: 0.5rem; color: #374151; }
    .info-box { background: #eff6ff; border: 1px solid #bfdbfe; border-radius: 12px; padding: 1.5rem; }
    .info-box h3 { font-size: 1.1rem; font-weight: 600; margin: 0 0 1rem; color: #1e3a5f; }
    .info-box ul { margin: 0; padding-left: 1.5rem; }
    .info-box li { margin-bottom: 0.75rem; color: #374151; }
    @media (max-width: 768px) {
      .form-row { grid-template-columns: 1fr; }
      .actions { flex-direction: column-reverse; }
    }
  `]
})
export class PharmacyRegisterComponent {
  private api = inject(ApiService);
  private toast = inject(ToastService);
  private router = inject(Router);

  step = signal(1);
  loading = signal(false);
  selectedFile = signal<File | null>(null);

  form = {
    name: '',
    address: '',
    latitude: null as number | null,
    longitude: null as number | null,
    phone: '',
    whatsapp_number: '',
    licence_number: '',
    owner_email: '',
    owner_first_name: '',
    owner_last_name: '',
    owner_password: '',
  };

  nextStep(): void {
    if (this.step() === 1) {
      // Validate step 1
      if (!this.form.name || !this.form.address || !this.form.latitude || !this.form.longitude || !this.form.phone) {
        this.toast.warning('Veuillez remplir tous les champs obligatoires');
        return;
      }
      if (this.form.latitude < 1.6 || this.form.latitude > 13.1) {
        this.toast.warning('Latitude hors bornes Cameroun (1.6-13.1)');
        return;
      }
      if (this.form.longitude < 8.4 || this.form.longitude > 16.2) {
        this.toast.warning('Longitude hors bornes Cameroun (8.4-16.2)');
        return;
      }
    }
    this.step.set(this.step() + 1);
  }

  prevStep(): void {
    this.step.set(this.step() - 1);
  }

  onFileSelected(event: any): void {
    const file = event.target.files[0];
    if (file) {
      if (file.size > 5 * 1024 * 1024) {
        this.toast.warning('Fichier trop volumineux (max 5MB)');
        return;
      }
      this.selectedFile.set(file);
    }
  }

  async submit(): Promise<void> {
    // Validate step 2
    if (!this.form.owner_email || !this.form.owner_first_name || !this.form.owner_last_name || !this.form.owner_password) {
      this.toast.warning('Veuillez remplir tous les champs obligatoires');
      return;
    }
    if (this.form.owner_password.length < 8) {
      this.toast.warning('Le mot de passe doit contenir au moins 8 caractères');
      return;
    }
    if (!this.form.phone.startsWith('+237')) {
      this.toast.warning('Le numéro doit commencer par +237');
      return;
    }

    this.loading.set(true);

    try {
      const formData = new FormData();
      
      // Add form fields
      Object.keys(this.form).forEach(key => {
        const value = (this.form as any)[key];
        if (value !== null && value !== '') {
          formData.append(key, value.toString());
        }
      });

      // Add file if selected
      if (this.selectedFile()) {
        formData.append('licence_document', this.selectedFile()!);
      }

      const response: any = await this.api.post('/pharmacies/register', formData, true).toPromise();

      if (response.success) {
        this.toast.success('Demande envoyée avec succès !');
        this.step.set(3);
      }
    } catch (error: any) {
      const errorMsg = error?.error?.detail || 'Erreur lors de l\'envoi de la demande';
      this.toast.error(errorMsg);
    } finally {
      this.loading.set(false);
    }
  }
}
