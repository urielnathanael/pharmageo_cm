// Nathanael Ketsiam — PharmaGeo CM — error.interceptor.ts
// Fix: suppression du ToastService dupliqué (conflit TS2395/TS2440)
import { inject } from '@angular/core';
import {
  HttpRequest,
  HttpEvent,
  HttpInterceptorFn,
  HttpErrorResponse,
} from '@angular/common/http';
import { Observable, throwError } from 'rxjs';
import { catchError } from 'rxjs/operators';
import { ToastService } from '../services/toast.service';

export interface ApiError {
  statusCode: number;
  message: string;
  url: string;
  method: string;
  timestamp: Date;
  details?: unknown;
  userMessage?: string;
}

// ── Functional interceptor (compatible Angular 19) ───────────────────────────
export const errorInterceptor: HttpInterceptorFn = (
  request: HttpRequest<unknown>,
  next: (req: HttpRequest<unknown>) => Observable<HttpEvent<unknown>>
): Observable<HttpEvent<unknown>> => {
  const toast = inject(ToastService);

  return next(request).pipe(
    catchError((error: HttpErrorResponse) => {
      const apiError = parseError(error, request);

      // N'affiche pas de toast pour les 401/403 (gérés par auth.interceptor)
      if (apiError.statusCode !== 401 && apiError.statusCode !== 403) {
        toast.error(apiError.userMessage ?? apiError.message);
      }

      return throwError(() => apiError);
    })
  );
};

function parseError(
  error: HttpErrorResponse,
  request: HttpRequest<unknown>
): ApiError {
  let message = 'Erreur serveur';
  let userMessage = message;
  const statusCode = error.status;

  if (error.error?.message) {
    message = error.error.message;
    userMessage = message;
  } else if (error.statusText) {
    message = error.statusText;
  }

  switch (statusCode) {
    case 0:
      userMessage = 'Erreur réseau. Vérifiez votre connexion.';
      break;
    case 400:
      userMessage = error.error?.message ?? 'Requête invalide';
      break;
    case 401:
      userMessage = 'Session expirée. Veuillez vous reconnecter.';
      break;
    case 403:
      userMessage = 'Accès refusé';
      break;
    case 404:
      userMessage = 'Ressource non trouvée';
      break;
    case 500:
      userMessage = 'Erreur serveur. Veuillez réessayer plus tard.';
      break;
    case 503:
      userMessage = 'Service indisponible. Veuillez réessayer plus tard.';
      break;
  }

  return {
    statusCode,
    message,
    userMessage,
    url: request.url,
    method: request.method,
    timestamp: new Date(),
    details: error.error,
  };
}
