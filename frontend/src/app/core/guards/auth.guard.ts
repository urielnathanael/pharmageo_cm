import { inject } from '@angular/core';
import {
  Router,
  CanActivateFn,
  ActivatedRouteSnapshot,
  RouterStateSnapshot,
} from '@angular/router';
import { AuthService } from '../services/auth.service';

/**
 * Guard d'authentification
 * Vérifie que l'utilisateur est connecté et possède un token valide
 */
export const authGuard: CanActivateFn = (
  route: ActivatedRouteSnapshot,
  state: RouterStateSnapshot
) => {
  const authService = inject(AuthService);
  const router = inject(Router);

  const accessToken = authService.getToken();
  if (accessToken && !isTokenExpired(accessToken)) {
    return true;
  }

  // Redirige vers la page de connexion
  router.navigate(['/auth/login'], {
    queryParams: { returnUrl: state.url },
  });
  return false;
};

/**
 * Guard de rôle
 * Vérifie que l'utilisateur a le rôle requis
 */
export const roleGuard = (
  allowedRoles: string | string[]
): CanActivateFn => {
  const roles = typeof allowedRoles === 'string' ? [allowedRoles] : allowedRoles;
  return (
    route: ActivatedRouteSnapshot,
    state: RouterStateSnapshot
  ) => {
    const authService = inject(AuthService);
    const router = inject(Router);

    const user = authService.currentUser();
    const userRole = user?.role;

    if (userRole && roles.includes(userRole)) {
      return true;
    }

    router.navigate(['/forbidden']);
    return false;
  };
};

/**
 * Vérifie si un token JWT est expiré
 */
export function isTokenExpired(token: string): boolean {
  try {
    const parts = token.split('.');
    if (parts.length !== 3) return true;

    const decoded = JSON.parse(atob(parts[1]));
    const expirationTime = decoded.exp * 1000; // exp est en secondes
    const now = new Date().getTime();

    return expirationTime < now;
  } catch {
    return true;
  }
}
