import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable, BehaviorSubject, Subject } from 'rxjs';
import { tap, catchError, map } from 'rxjs/operators';
import { of } from 'rxjs';
import { environment } from '../../../environments/environment';

export interface Pharmacy {
  id: string;
  name: string;
  address: string;
  latitude: number;
  longitude: number;
  phoneNumber: string;
  distance?: number;
  status: PharmacyStatus;
  isPartner: boolean;
  isVerified: boolean;
  openingHours: OpeningHours;
  stockAvailability: StockAvailabilityStatus;
  lastSyncTime: string;
}

export interface OpeningHours {
  [day: string]: {
    open: string;
    close: string;
    isClosed?: boolean;
  };
}

export type PharmacyStatus = 'available' | 'rupture' | 'partner';
export type StockAvailabilityStatus = 'available_only' | 'open_now' | 'closed';

export interface PharmacyListResponse {
  success: boolean;
  data: Pharmacy[];
  message: string;
}

export interface PharmacyDetailResponse {
  success: boolean;
  data: Pharmacy & {
    stock: MedicationStock[];
    activeNetworkCount: number;
  };
  message: string;
}

export interface MedicationStock {
  id: string;
  name: string;
  dosage: string;
  laboratory: string;
  form: string;
  availableQuantity: number;
  totalQuantity: number;
  lastSyncTime: string;
  estimatedDeliveryTime: string;
}

export interface PharmacySearchQuery {
  q?: string;
  latitude?: number;
  longitude?: number;
  radiusKm?: number;
  medicationId?: string;
}

@Injectable({ providedIn: 'root' })
export class PharmacyService {
  private readonly apiUrl = environment.apiUrl;
  private readonly pharmacyCache$ = new BehaviorSubject<Pharmacy[]>([]);
  private readonly selectedPharmacy$ = new BehaviorSubject<Pharmacy | null>(null);
  private readonly loading$ = new BehaviorSubject(false);
  private readonly error$ = new BehaviorSubject<string | null>(null);
  private readonly searchSubject$ = new Subject<PharmacySearchQuery>();

  pharmacies = this.pharmacyCache$.asObservable();
  selectedPharmacy = this.selectedPharmacy$.asObservable();
  loading = this.loading$.asObservable();
  error = this.error$.asObservable();
  search$ = this.searchSubject$.asObservable();

  constructor(private http: HttpClient) {}

  /**
   * Récupère la liste des pharmacies avec filtres optionnels
   */
  getPharmacies(query?: PharmacySearchQuery): Observable<Pharmacy[]> {
    this.loading$.next(true);
    this.error$.next(null);

    let params = new HttpParams();
    if (query) {
      if (query.q) params = params.set('q', query.q);
      if (query.latitude) params = params.set('latitude', query.latitude.toString());
      if (query.longitude) params = params.set('longitude', query.longitude.toString());
      if (query.radiusKm) params = params.set('radiusKm', query.radiusKm.toString());
      if (query.medicationId) params = params.set('medicationId', query.medicationId);
    }

    return this.http
      .get<PharmacyListResponse>(`${this.apiUrl}/pharmacies`, { params })
      .pipe(
        tap((response) => {
          if (response.success) {
            this.pharmacyCache$.next(response.data);
            this.loading$.next(false);
          }
        }),
        map(response => response.data),
        catchError((err) => {
          const errorMsg =
            err.error?.message || 'Erreur lors du chargement des pharmacies';
          this.error$.next(errorMsg);
          this.loading$.next(false);
          return of(this.pharmacyCache$.value);
        })
      );
  }

  /**
   * Récupère les détails d'une pharmacie spécifique
   */
  getPharmacyDetail(pharmacyId: string): Observable<Pharmacy & { stock: MedicationStock[]; activeNetworkCount: number }> {
    this.loading$.next(true);
    this.error$.next(null);

    return this.http
      .get<PharmacyDetailResponse>(`${this.apiUrl}/pharmacies/${pharmacyId}`)
      .pipe(
        tap((response) => {
          if (response.success) {
            this.selectedPharmacy$.next(response.data);
            this.loading$.next(false);
          }
        }),
        map(response => response.data),
        catchError((err) => {
          const errorMsg =
            err.error?.message || 'Erreur lors du chargement de la pharmacie';
          this.error$.next(errorMsg);
          this.loading$.next(false);
          throw errorMsg;
        })
      );
  }

  /**
   * Recherche de médicaments dans une pharmacie
   */
  searchMedicationInPharmacy(
    pharmacyId: string,
    query: string
  ): Observable<MedicationStock[]> {
    return this.http
      .get<{ success: boolean; data: MedicationStock[]; message: string }>(
        `${this.apiUrl}/pharmacies/${pharmacyId}/search`,
        { params: { q: query } }
      )
      .pipe(
        map(response => response.data),
        catchError((err) => {
          this.error$.next(err.error?.message || 'Erreur de recherche');
          return of([]);
        })
      );
  }

  /**
   * Sélectionne une pharmacie (pour la vue détail)
   */
  selectPharmacy(pharmacy: Pharmacy | null): void {
    this.selectedPharmacy$.next(pharmacy);
  }

  /**
   * Déclenche une recherche (observable pour debounce)
   */
  triggerSearch(query: PharmacySearchQuery): void {
    this.searchSubject$.next(query);
  }

  /**
   * Calcule la distance entre deux points (Haversine)
   */
  calculateDistance(
    lat1: number,
    lon1: number,
    lat2: number,
    lon2: number
  ): number {
    const R = 6371; // Rayon de la Terre en km
    const dLat = ((lat2 - lat1) * Math.PI) / 180;
    const dLon = ((lon2 - lon1) * Math.PI) / 180;
    const a =
      Math.sin(dLat / 2) * Math.sin(dLat / 2) +
      Math.cos((lat1 * Math.PI) / 180) *
        Math.cos((lat2 * Math.PI) / 180) *
        Math.sin(dLon / 2) *
        Math.sin(dLon / 2);
    const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
    return R * c;
  }

  /**
   * Obtient le cache actuel
   */
  getCache(): Pharmacy[] {
    return this.pharmacyCache$.value;
  }
}
