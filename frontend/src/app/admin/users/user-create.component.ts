// Nathanael Ketsiam — PharmaGeo CM — user-create.component.ts
import { Component, inject, signal } from '@angular/core';
import { Router, RouterLink } from '@angular/router';
import { ReactiveFormsModule, FormBuilder, Validators, AbstractControl } from '@angular/forms';
import { NgIf } from '@angular/common';
import { UserAdminService } from '../../core/services/user-admin.service';
import { ToastService } from '../../core/services/toast.service';
import { HeaderComponent } from '../../layout/header/header.component';
import { FooterComponent } from '../../layout/footer/footer.component';

@Component({
  selector: 'app-user-create',
  standalone: true,
  imports: [ReactiveFormsModule, NgIf, RouterLink, HeaderComponent, FooterComponent],
  templateUrl: './user-create.component.html',
  styleUrls: ['./users-list.component.scss']
})
export class UserCreateComponent {
  private fb = inject(FormBuilder);
  private userSvc = inject(UserAdminService);
  private toast = inject(ToastService);
  private router = inject(Router);

  submitting = signal(false);

  form = this.fb.group({
    first_name: ['', [Validators.required, Validators.minLength(2)]],
    last_name:  ['', [Validators.required, Validators.minLength(2)]],
    email:      ['', [Validators.required, Validators.email]],
    phone:      ['', [Validators.pattern(/^\+237[0-9]{9}$/)]],
    role:       ['patient', Validators.required],
    password:   ['', [Validators.required, Validators.minLength(8), this.passwordStrength]]
  });

  private passwordStrength(c: AbstractControl) {
    const v = c.value ?? '';
    if (!/[A-Z]/.test(v)) return { noUppercase: true };
    if (!/[0-9]/.test(v)) return { noDigit: true };
    return null;
  }

  f(name: string) { return this.form.get(name); }
  hasError(name: string, err: string) { return this.f(name)?.hasError(err) && this.f(name)?.touched; }

  submit(): void {
    if (this.form.invalid) { this.form.markAllAsTouched(); return; }
    this.submitting.set(true);
    this.userSvc.createUser(this.form.value as any).subscribe({
      next: res => {
        if (res.success) {
          this.toast.success('Utilisateur créé avec succès');
          this.router.navigate(['/admin/users']);
        } else {
          this.toast.error(res.message || 'Erreur lors de la création');
        }
        this.submitting.set(false);
      },
      error: (err: unknown) => {
        this.toast.error((err as any).userMessage || 'Erreur lors de la création');
        this.submitting.set(false);
      }
    });
  }
}
