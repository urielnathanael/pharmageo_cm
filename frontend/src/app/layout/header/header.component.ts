// Nathanael Ketsiam — PharmaGeo CM — header.component.ts
import { Component, inject } from '@angular/core';
import { RouterLink, RouterLinkActive } from '@angular/router';
import { NgIf, NgClass } from '@angular/common';
import { AuthService } from '../../core/services/auth.service';

@Component({
  selector: 'app-header',
  standalone: true,
  imports: [RouterLink, RouterLinkActive, NgIf, NgClass],
  templateUrl: './header.component.html',
  styleUrls: ['./header.component.scss']
})
export class HeaderComponent {
  auth = inject(AuthService);
  menuOpen = false;

  get user() { return this.auth.currentUser(); }
  get isAdmin() { return this.auth.hasRole('admin', 'super_admin'); }
  get isSuperAdmin() { return this.auth.hasRole('super_admin'); }
  get isPharmacien() { return this.auth.hasRole('pharmacien'); }
  get isPatient() { return this.auth.hasRole('patient'); }

  roleLabel(): string {
    const map: Record<string, string> = {
      super_admin: 'Super Admin', admin: 'Admin',
      pharmacien: 'Pharmacien', patient: 'Patient'
    };
    return map[this.user?.role ?? ''] ?? '';
  }

  roleBadgeClass(): string {
    const map: Record<string, string> = {
      super_admin: 'badge--purple', admin: 'badge--red',
      pharmacien: 'badge--blue', patient: 'badge--green'
    };
    return map[this.user?.role ?? ''] ?? '';
  }

  logout() { this.auth.logout(); }
  toggleMenu() { this.menuOpen = !this.menuOpen; }
}
