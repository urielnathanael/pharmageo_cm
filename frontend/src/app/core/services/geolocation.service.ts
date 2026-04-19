import { Injectable, inject } from '@angular/core';
import { BehaviorSubject, Observable } from 'rxjs';

export interface GeolocationCoordinates {
  latitude: number;
  longitude: number;
  accuracy: number;
}

export interface GeolocationError {
  code: GeolocationErrorCode;
  message: string;
}

export enum GeolocationErrorCode {
  PERMISSION_DENIED = 'PERMISSION_DENIED',
  POSITION_UNAVAILABLE = 'POSITION_UNAVAILABLE',
  TIMEOUT = 'TIMEOUT',
  UNKNOWN = 'UNKNOWN',
}

@Injectable({ providedIn: 'root' })
export class GeolocationService {
  private readonly userLocation$ = new BehaviorSubject<GeolocationCoordinates | null>(null);
  private readonly loading$ = new BehaviorSubject(false);
  private readonly error$ = new BehaviorSubject<GeolocationError | null>(null);

  userLocation = this.userLocation$.asObservable();
  loading = this.loading$.asObservable();
  error = this.error$.asObservable();

  getCurrentLocation(): Observable<GeolocationCoordinates | null> {
    // Retourne la localisation actuelle si disponible
    return this.userLocation$;
  }

  requestUserLocation(): Observable<GeolocationCoordinates | null> {
    if (!navigator.geolocation) {
      this.error$.next({
        code: GeolocationErrorCode.POSITION_UNAVAILABLE,
        message: 'La géolocalisation n\'est pas supportée par ce navigateur',
      });
      return this.userLocation$;
    }

    this.loading$.next(true);
    this.error$.next(null);

    navigator.geolocation.getCurrentPosition(
      (position) => {
        const coords: GeolocationCoordinates = {
          latitude: position.coords.latitude,
          longitude: position.coords.longitude,
          accuracy: position.coords.accuracy,
        };
        this.userLocation$.next(coords);
        this.loading$.next(false);
      },
      (positionError) => {
        let errorCode: GeolocationErrorCode;
        let message: string;

        switch (positionError.code) {
          case positionError.PERMISSION_DENIED:
            errorCode = GeolocationErrorCode.PERMISSION_DENIED;
            message = 'Permission de géolocalisation refusée';
            break;
          case positionError.POSITION_UNAVAILABLE:
            errorCode = GeolocationErrorCode.POSITION_UNAVAILABLE;
            message = 'Position indisponible';
            break;
          case positionError.TIMEOUT:
            errorCode = GeolocationErrorCode.TIMEOUT;
            message = 'Délai d\'attente dépassé';
            break;
          default:
            errorCode = GeolocationErrorCode.UNKNOWN;
            message = 'Erreur inconnue de géolocalisation';
        }

        this.error$.next({ code: errorCode, message });
        this.loading$.next(false);
      },
      {
        enableHighAccuracy: false,
        timeout: 10000,
        maximumAge: 300000, // 5 min cache
      }
    );

    return this.userLocation$;
  }

  clearLocation(): void {
    this.userLocation$.next(null);
    this.error$.next(null);
  }
}
