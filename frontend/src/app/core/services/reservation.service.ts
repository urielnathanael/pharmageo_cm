import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, BehaviorSubject } from 'rxjs';
import { tap, catchError, map } from 'rxjs/operators';
import { of } from 'rxjs';
import { environment } from '../../../environments/environment';

export interface ReservationRequest {
  pharmacyId: string;
  medicationId: string;
  quantity: number;
}

export interface Reservation {
  id: string;
  patientId: string;
  pharmacyId: string;
  medicationId: string;
  medicationName: string;
  quantity: number;
  pharmacyName: string;
  pharmacyPhone: string;
  status: ReservationStatus;
  createdAt: string;
  confirmedAt?: string;
  deliveryEstimate: string;
}

export type ReservationStatus =
  | 'pending'
  | 'confirmed'
  | 'ready'
  | 'delivered'
  | 'cancelled';

export interface ReservationResponse {
  success: boolean;
  data: Reservation;
  message: string;
}

export interface ReservationListResponse {
  success: boolean;
  data: Reservation[];
  message: string;
}

@Injectable({ providedIn: 'root' })
export class ReservationService {
  private readonly apiUrl = environment.apiUrl;
  private readonly reservations$ = new BehaviorSubject<Reservation[]>([]);
  private readonly loading$ = new BehaviorSubject(false);
  private readonly error$ = new BehaviorSubject<string | null>(null);
  private readonly successMessage$ = new BehaviorSubject<string | null>(null);

  reservations = this.reservations$.asObservable();
  loading = this.loading$.asObservable();
  error = this.error$.asObservable();
  successMessage = this.successMessage$.asObservable();

  constructor(private http: HttpClient) {}

  /**
   * Crée une nouvelle réservation
   */
  createReservation(request: ReservationRequest): Observable<Reservation> {
    this.loading$.next(true);
    this.error$.next(null);
    this.successMessage$.next(null);

    return this.http
      .post<ReservationResponse>(`${this.apiUrl}/reservations`, request)
      .pipe(
        tap((response) => {
          if (response.success) {
            this.successMessage$.next(response.message);
            this.loading$.next(false);
            const current = this.reservations$.value;
            this.reservations$.next([...current, response.data]);
          }
        }),
        map(response => response.data),
        catchError((err) => {
          const errorMsg =
            err.error?.message || 'Erreur lors de la création de la réservation';
          this.error$.next(errorMsg);
          this.loading$.next(false);
          throw errorMsg;
        })
      );
  }

  /**
   * Récupère les réservations de l'utilisateur
   */
  getUserReservations(): Observable<Reservation[]> {
    this.loading$.next(true);
    this.error$.next(null);

    return this.http
      .get<ReservationListResponse>(`${this.apiUrl}/reservations`)
      .pipe(
        tap((response) => {
          if (response.success) {
            this.reservations$.next(response.data);
            this.loading$.next(false);
          }
        }),
        map(response => response.data),
        catchError((err) => {
          const errorMsg =
            err.error?.message || 'Erreur lors de la récupération des réservations';
          this.error$.next(errorMsg);
          this.loading$.next(false);
          return of(this.reservations$.value);
        })
      );
  }

  /**
   * Récupère le statut d'une réservation
   */
  getReservationStatus(reservationId: string): Observable<Reservation> {
    return this.http
      .get<ReservationResponse>(`${this.apiUrl}/reservations/${reservationId}`)
      .pipe(
        map(response => response.data),
        catchError((err) => {
          this.error$.next(err.error?.message || 'Erreur de statut');
          throw err;
        })
      );
  }

  /**
   * Annule une réservation
   */
  cancelReservation(reservationId: string): Observable<Reservation> {
    this.loading$.next(true);
    this.error$.next(null);

    return this.http
      .post<ReservationResponse>(
        `${this.apiUrl}/reservations/${reservationId}/cancel`,
        {}
      )
      .pipe(
        tap((response) => {
          if (response.success) {
            this.successMessage$.next('Réservation annulée');
            this.loading$.next(false);
            const current = this.reservations$.value;
            const updated = current.map((r) =>
              r.id === reservationId ? (response.data as Reservation) : r
            );
            this.reservations$.next(updated);
          }
        }),
        map(response => response.data),
        catchError((err) => {
          const errorMsg =
            err.error?.message || 'Erreur lors de l\'annulation';
          this.error$.next(errorMsg);
          this.loading$.next(false);
          throw errorMsg;
        })
      );
  }

  /**
   * Efface le message de succès
   */
  clearSuccessMessage(): void {
    this.successMessage$.next(null);
  }

  /**
   * Efface le message d'erreur
   */
  clearError(): void {
    this.error$.next(null);
  }
}
