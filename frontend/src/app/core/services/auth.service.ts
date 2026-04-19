// Nathanael Ketsiam — PharmaGeo CM — auth.service.ts
import { Injectable, signal } from '@angular/core';
import { Router } from '@angular/router';
import { Observable, tap } from 'rxjs';
import { ApiService } from './api.service';
import { User, ApiResponse } from '../models/user.model';

interface LoginResponse {
  access_token:  string;
  refresh_token: string;
  token_type:    string;
  expires_in:    number;
  user:          User;
}

// Réponse intermédiaire quand 2FA est requis (TÂCHE H)
interface TwoFAPendingResponse {
  step:       '2fa_required';
  temp_token: string;
}

interface RefreshResponse {
  access_token:  string;
  refresh_token: string;
  token_type:    string;
  expires_in:    number;
}

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly ACCESS_KEY  = 'pharmageo_access';
  private readonly REFRESH_KEY = 'pharmageo_refresh';
  private readonly USER_KEY    = 'pharmageo_user';

  currentUser = signal<User | null>(this.loadUser());

  constructor(private api: ApiService, private router: Router) {}

  login(email: string, password: string): Observable<ApiResponse<LoginResponse | TwoFAPendingResponse>> {
    return this.api.post<LoginResponse | TwoFAPendingResponse>('/auth/login', { email, password }).pipe(
      tap(res => {
        if (!res.success || !res.data) return;
        // Cas 1 : 2FA requis → rediriger vers la page de vérification TOTP
        const data = res.data as any;
        if (data.step === '2fa_required') {
          this.router.navigate(['/auth/2fa'], { queryParams: { temp_token: data.temp_token } });
          return;
        }
        // Cas 2 : Login direct (pas de 2FA)
        const loginData = res.data as LoginResponse;
        if (loginData.access_token) {
          localStorage.setItem(this.ACCESS_KEY,  loginData.access_token);
          localStorage.setItem(this.REFRESH_KEY, loginData.refresh_token);
          localStorage.setItem(this.USER_KEY,    JSON.stringify(loginData.user));
          this.currentUser.set(loginData.user);
        }
      })
    );
  }

  logout(): void {
    const refresh = localStorage.getItem(this.REFRESH_KEY);
    if (refresh) {
      this.api.post('/auth/logout', { refresh_token: refresh }).subscribe({
        error: () => {}
      });
    }
    localStorage.removeItem(this.ACCESS_KEY);
    localStorage.removeItem(this.REFRESH_KEY);
    localStorage.removeItem(this.USER_KEY);
    this.currentUser.set(null);
    this.router.navigate(['/login']);
  }

  refreshToken(): Observable<ApiResponse<RefreshResponse>> {
    const refresh = localStorage.getItem(this.REFRESH_KEY);
    return this.api.post<RefreshResponse>('/auth/refresh', { refresh_token: refresh }).pipe(
      tap(res => {
        if (res.success && res.data) {
          localStorage.setItem(this.ACCESS_KEY, res.data.access_token);
          if (res.data.refresh_token) {
            localStorage.setItem(this.REFRESH_KEY, res.data.refresh_token);
          }
        }
      })
    );
  }

  getToken(): string | null { return localStorage.getItem(this.ACCESS_KEY); }

  isLoggedIn(): boolean { return !!this.getToken() && !!this.currentUser(); }

  hasRole(...roles: string[]): boolean {
    const user = this.currentUser();
    return user ? roles.includes(user.role) : false;
  }

  isAdmin(): boolean      { return this.hasRole('admin', 'super_admin'); }
  isPharmacien(): boolean { return this.hasRole('pharmacien'); }
  isPatient(): boolean    { return this.hasRole('patient'); }

  private loadUser(): User | null {
    try {
      const raw = localStorage.getItem(this.USER_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch { return null; }
  }
}

