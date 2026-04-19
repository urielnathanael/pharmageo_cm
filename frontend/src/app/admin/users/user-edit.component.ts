// Nathanael Ketsiam — PharmaGeo CM — user-edit.component.ts
import { Component, OnInit, inject, signal } from '@angular/core';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { ReactiveFormsModule, FormBuilder, Validators } from '@angular/forms';
import { NgIf } from '@angular/common';
import { UserAdminService } from '../../core/services/user-admin.service';
import { ToastService } from '../../core/services/toast.service';
import { HeaderComponent } from '../../layout/header/header.component';
import { FooterComponent } from '../../layout/footer/footer.component';

@Component({
  selector: 'app-user-edit', standalone: true,
  imports: [ReactiveFormsModule, RouterLink, NgIf, HeaderComponent, FooterComponent],
  template: `
    <app-header></app-header>
    <main class="page-container">
      <div class="page-header">
        <a [routerLink]="['/admin/users', userId]" class="back-link">← Retour au profil</a>
        <h1>✏️ Modifier l'utilisateur</h1>
      </div>
      <div class="form-card">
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
              <span class="error-msg" *ngIf="f('last_name')?.invalid && f('last_name')?.touched">Requis</span>
            </div>
          </div>
          <div class="form-group">
            <label>Téléphone</label>
            <input formControlName="phone" placeholder="+237612345678" />
          </div>
          <div class="form-actions">
            <a [routerLink]="['/admin/users', userId]" class="btn btn-ghost">Annuler</a>
            <button type="submit" class="btn btn-primary" [disabled]="form.invalid || submitting()">
              {{ submitting() ? 'Enregistrement...' : '💾 Enregistrer les modifications' }}
            </button>
          </div>
        </form>
      </div>
    </main>
    <app-footer></app-footer>
  `,
  styleUrls: ['./users-list.component.scss']
})
export class UserEditComponent implements OnInit {
  private route = inject(ActivatedRoute);
  private router = inject(Router);
  private userSvc = inject(UserAdminService);
  private toast = inject(ToastService);
  private fb = inject(FormBuilder);

  userId = '';
  submitting = signal(false);

  form = this.fb.group({
    first_name: ['', [Validators.required, Validators.minLength(2)]],
    last_name:  ['', [Validators.required, Validators.minLength(2)]],
    phone:      ['']
  });

  f(n: string) { return this.form.get(n); }

  ngOnInit(): void {
    this.userId = this.route.snapshot.params['id'];
    this.userSvc.getUserById(this.userId).subscribe({
      next: res => {
        if (res.success) {
          this.form.patchValue({
            first_name: res.data.first_name,
            last_name:  res.data.last_name,
            phone:      res.data.phone ?? ''
          });
        }
      }
    });
  }

  submit(): void {
    if (this.form.invalid) { this.form.markAllAsTouched(); return; }
    this.submitting.set(true);
    this.userSvc.updateUser(this.userId, this.form.value as any).subscribe({
      next: res => {
        if (res.success) {
          this.toast.success('Utilisateur modifié avec succès');
          this.router.navigate(['/admin/users', this.userId]);
        } else {
          this.toast.error(res.message || 'Erreur lors de la modification');
        }
        this.submitting.set(false);
      },
      error: err => { this.toast.error(err.userMessage); this.submitting.set(false); }
    });
  }
}
