// Nathanael Ketsiam — PharmaGeo CM — api.service.ts
import { Injectable } from '@angular/core';
import { HttpClient, HttpParams, HttpErrorResponse } from '@angular/common/http';
import { Observable, throwError, timer } from 'rxjs';
import { timeout, retry, catchError, mergeMap } from 'rxjs/operators';
import { environment } from '../../../environments/environment';
import { ApiResponse } from '../models/user.model';

@Injectable({ providedIn: 'root' })
export class ApiService {
  private readonly baseUrl = environment.apiUrl;
  private readonly TIMEOUT_MS = 15000;
  private readonly MAX_RETRIES = 2;

  constructor(private http: HttpClient) {}

  get<T>(path: string, params?: Record<string, string | number | boolean>): Observable<ApiResponse<T>> {
    let httpParams = new HttpParams();
    if (params) {
      Object.entries(params).forEach(([k, v]) => {
        if (v !== null && v !== undefined && v !== '') {
          httpParams = httpParams.set(k, String(v));
        }
      });
    }
    return this.http.get<ApiResponse<T>>(`${this.baseUrl}${path}`, { params: httpParams }).pipe(
      timeout(this.TIMEOUT_MS),
      retry({ count: this.MAX_RETRIES, delay: (err, attempt) => this.retryDelay(err, attempt) }),
      catchError(this.handleError)
    );
  }

  post<T>(path: string, body: unknown, isFormData: boolean = false): Observable<ApiResponse<T>> {
    const options = isFormData ? {} : {};
    return this.http.post<ApiResponse<T>>(`${this.baseUrl}${path}`, body, options).pipe(
      timeout(this.TIMEOUT_MS),
      catchError(this.handleError)
    );
  }

  put<T>(path: string, body: unknown): Observable<ApiResponse<T>> {
    return this.http.put<ApiResponse<T>>(`${this.baseUrl}${path}`, body).pipe(
      timeout(this.TIMEOUT_MS),
      catchError(this.handleError)
    );
  }

  patch<T>(path: string, body: unknown): Observable<ApiResponse<T>> {
    return this.http.patch<ApiResponse<T>>(`${this.baseUrl}${path}`, body).pipe(
      timeout(this.TIMEOUT_MS),
      catchError(this.handleError)
    );
  }

  delete<T>(path: string): Observable<ApiResponse<T>> {
    return this.http.delete<ApiResponse<T>>(`${this.baseUrl}${path}`).pipe(
      timeout(this.TIMEOUT_MS),
      catchError(this.handleError)
    );
  }

  private retryDelay(error: HttpErrorResponse, attempt: number): Observable<number> {
    // Ne pas retry sur les erreurs 4xx (client error)
    if (error?.status >= 400 && error?.status < 500) {
      return throwError(() => error);
    }
    return timer(attempt * 1000);
  }

  private handleError(error: HttpErrorResponse): Observable<never> {
    let message = 'Une erreur est survenue. Veuillez réessayer.';
    if (error.status === 0) {
      message = 'Impossible de contacter le serveur. Vérifiez votre connexion.';
    } else if (error.status === 401) {
      message = 'Session expirée. Veuillez vous reconnecter.';
    } else if (error.status === 403) {
      message = 'Accès refusé. Vous n\'avez pas les droits nécessaires.';
    } else if (error.status === 404) {
      message = 'Ressource introuvable.';
    } else if (error.status >= 500) {
      message = 'Erreur serveur. Veuillez réessayer dans quelques instants.';
    } else if (error.error?.message) {
      message = error.error.message;
    }
    return throwError(() => ({ ...error, userMessage: message }));
  }
}
