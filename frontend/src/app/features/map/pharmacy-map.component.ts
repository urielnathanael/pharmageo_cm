import {
  Component,
  OnInit,
  OnDestroy,
  ViewChild,
  ElementRef,
  signal,
  computed,
  effect,
} from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpClientModule } from '@angular/common/http';
import { Subject, debounceTime, distinctUntilChanged, takeUntil } from 'rxjs';
import L, { Marker, LatLngExpression } from 'leaflet';
// import 'leaflet.markercluster';

import { PharmacyService, Pharmacy, PharmacyStatus } from '../../core/services/pharmacy.service';
import { GeolocationService, GeolocationCoordinates } from '../../core/services/geolocation.service';
import { PharmacyDetailModalComponent } from './pharmacy-detail-modal.component';

interface MarkerData {
  marker: Marker;
  pharmacy: Pharmacy | null;
}

@Component({
  selector: 'app-pharmacy-map',
  standalone: true,
  imports: [CommonModule, FormsModule, HttpClientModule, PharmacyDetailModalComponent],
  templateUrl: './pharmacy-map.component.html',
  styleUrls: ['./pharmacy-map.component.scss'],
})
export class PharmacyMapComponent implements OnInit, OnDestroy {
  @ViewChild('mapContainer') mapContainer!: ElementRef<HTMLDivElement>;
  @ViewChild('detailModal') detailModal!: PharmacyDetailModalComponent;

  public map!: L.Map;
  private markerClusterGroup!: any; // leaflet.markercluster plugin
  private markersMap = new Map<string, MarkerData>();
  private destroy$ = new Subject<void>();
  private searchSubject$ = new Subject<string>();

  // Signals
  searchQuery = signal('');
  userLocation = signal<GeolocationCoordinates | null>(null);
  selectedPharmacy = signal<Pharmacy | null>(null);
  isMapReady = signal(false);
  isLoading = signal(false);
  errorMessage = signal<string | null>(null);
  showDetailModal = signal(false);
  locationError = signal<string | null>(null);
  zoomLevel = signal(13);
  mapCenter = signal<[number, number]>([3.848, 11.502]); // Yaoundé par défaut

  // Computed
  filteredPharmacies = computed(() => {
    const pharmacies = this.pharmacies();
    const query = this.searchQuery().toLowerCase();
    if (!query) return pharmacies;
    return pharmacies.filter(
      (p) =>
        p.name.toLowerCase().includes(query) ||
        p.address.toLowerCase().includes(query)
    );
  });

  pharmacies = signal<Pharmacy[]>([]);

  constructor(
    private pharmacyService: PharmacyService,
    private geolocationService: GeolocationService
  ) {
    // Effect pour mettre à jour les marqueurs quand les pharmacies changent
    effect(
      () => {
        const pharmacies = this.filteredPharmacies();
        if (this.map) {
          this.updateMapMarkers(pharmacies);
        }
      },
      { allowSignalWrites: true }
    );

    // Effect pour la géolocalisation
    effect(
      () => {
        const location = this.userLocation();
        if (location && this.map) {
          this.map.setView([location.latitude, location.longitude], 14);
          this.addUserLocationMarker(location);
        }
      },
      { allowSignalWrites: true }
    );
  }

  ngOnInit(): void {
    this.initializeMap();
    this.loadPharmacies();
    this.setupSearch();
    this.requestUserLocation();
  }

  ngOnDestroy(): void {
    this.destroy$.next();
    this.destroy$.complete();
  }

  /**
   * Initialise la carte Leaflet
   */
  private initializeMap(): void {
    setTimeout(() => {
      if (!this.mapContainer) return;

      // Configuration de base
      this.map = L.map(this.mapContainer.nativeElement, {
        center: this.mapCenter() as LatLngExpression,
        zoom: this.zoomLevel(),
        attributionControl: true,
        zoomControl: true,
      });

      // Ajoute le provider de tuiles OpenStreetMap (dark theme)
      L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
        attribution:
          '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>',
        subdomains: 'abcd',
        maxZoom: 19,
      }).addTo(this.map);

      // Initialise le groupe de clustering
      // initialisation sans clustering (librairie manquante)
      /* 
      this.markerClusterGroup = (L as any).markerClusterGroup({
        maxClusterRadius: 80,
        ...
      });
      this.map.addLayer(this.markerClusterGroup);
      */

      // Event listeners
      this.map.on('zoomend', () => {
        this.zoomLevel.set(this.map.getZoom());
      });

      this.isMapReady.set(true);
    });
  }

  /**
   * Charge les pharmacies depuis l'API
   */
  private loadPharmacies(): void {
    this.isLoading.set(true);
    this.errorMessage.set(null);

    this.pharmacyService
      .getPharmacies({
        latitude: this.userLocation()?.latitude,
        longitude: this.userLocation()?.longitude,
        radiusKm: 50,
      })
      .pipe(takeUntil(this.destroy$))
      .subscribe({
        next: (pharmacies: Pharmacy[]) => {
          this.pharmacies.set(pharmacies);
          this.isLoading.set(false);
        },
        error: (err: any) => {
          this.errorMessage.set(
            err?.message || 'Erreur lors du chargement des pharmacies'
          );
          this.isLoading.set(false);
        },
      });
  }

  /**
   * Met à jour les marqueurs sur la carte
   */
  private updateMapMarkers(pharmacies: Pharmacy[]): void {
    // Efface les anciens marqueurs
    this.markersMap.forEach(m => this.map.removeLayer(m.marker));
    this.markersMap.clear();

    pharmacies.forEach((pharmacy) => {
      const marker = this.createPharmacyMarker(pharmacy);
      marker.addTo(this.map); // Ajout direct à la carte
      this.markersMap.set(pharmacy.id, { marker, pharmacy });
    });
  }

  /**
   * Crée un marqueur custom pour une pharmacie
   */
  private createPharmacyMarker(pharmacy: Pharmacy): Marker {
    const iconHtml = this.getMarkerIconHtml(pharmacy.status);
    const icon = L.divIcon({
      html: iconHtml,
      className: 'pharmacy-marker-custom',
      iconSize: L.point(40, 40),
      iconAnchor: L.point(20, 40),
      popupAnchor: L.point(0, -40),
    });

    const marker = L.marker([pharmacy.latitude, pharmacy.longitude], { icon });

    // Popup au clic
    marker.on('click', () => {
      this.selectedPharmacy.set(pharmacy);
      this.showDetailModal.set(true);
    });

    // Tooltip au survol
    marker.bindTooltip(pharmacy.name, {
      permanent: false,
      direction: 'top',
      offset: L.point(0, -10),
      className: 'pharmacy-tooltip',
    });

    return marker;
  }

  /**
   * Génère le HTML du marqueur selon le statut
   */
  private getMarkerIconHtml(status: PharmacyStatus): string {
    const colors: Record<PharmacyStatus, string> = {
      available: '#1dd1a1',
      rupture: '#f39c12',
      partner: '#3498db',
    };

    const color = colors[status];
    return `
      <svg width="40" height="40" viewBox="0 0 40 40" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <filter id="shadow" x="-50%" y="-50%" width="200%" height="200%">
            <feDropShadow dx="0" dy="2" stdDeviation="3" flood-opacity="0.3"/>
          </filter>
        </defs>
        <rect width="40" height="40" rx="8" fill="${color}" filter="url(#shadow)"/>
        <text x="50%" y="50%" dominant-baseline="middle" text-anchor="middle" font-size="24" fill="white" font-weight="bold">
          ✚
        </text>
      </svg>
    `;
  }

  /**
   * Ajoute un marqueur pour la localisation de l'utilisateur
   */
  private addUserLocationMarker(location: GeolocationCoordinates): void {
    const userIcon = L.divIcon({
      html: `
        <svg width="32" height="32" viewBox="0 0 32 32" xmlns="http://www.w3.org/2000/svg">
          <circle cx="16" cy="16" r="12" fill="#3498db" opacity="0.3"/>
          <circle cx="16" cy="16" r="8" fill="#3498db"/>
          <circle cx="16" cy="16" r="4" fill="white"/>
        </svg>
      `,
      className: 'user-location-marker',
      iconSize: L.point(32, 32),
      iconAnchor: L.point(16, 16),
    });

    // Efface l'ancien marqueur utilisateur s'il existe
    const existingMarker = this.markersMap.get('user-location');
    if (existingMarker) {
      this.map.removeLayer(existingMarker.marker);
    }

    const marker = L.marker([location.latitude, location.longitude], {
      icon: userIcon,
    }).addTo(this.map);

    this.markersMap.set('user-location', { marker, pharmacy: null as any });
  }

  /**
   * Demande la géolocalisation de l'utilisateur
   */
  requestUserLocation(): void {
    this.locationError.set(null);
    this.geolocationService
      .requestUserLocation()
      .pipe(takeUntil(this.destroy$))
      .subscribe((location: GeolocationCoordinates | null) => {
        if (location) {
          this.userLocation.set(location);
        }
      });

    this.geolocationService.error.pipe(takeUntil(this.destroy$)).subscribe((err: any) => {
      if (err) {
        this.locationError.set(err.message || 'Erreur de géolocalisation');
      }
    });
  }

  /**
   * Configure la recherche avec debounce
   */
  private setupSearch(): void {
    this.searchSubject$
      .pipe(
        debounceTime(300),
        distinctUntilChanged(),
        takeUntil(this.destroy$)
      )
      .subscribe((query) => {
        this.searchQuery.set(query);
      });
  }

  /**
   * Gère l'input de recherche
   */
  onSearchInput(event: Event): void {
    const value = (event.target as HTMLInputElement).value;
    this.searchSubject$.next(value);
  }

  /**
   * Centre la carte sur une pharmacie
   */
  centerOnPharmacy(pharmacy: Pharmacy): void {
    this.map.setView([pharmacy.latitude, pharmacy.longitude], 15);
  }

  /**
   * Réinitialise la carte
   */
  resetMap(): void {
    this.map.setView(this.mapCenter() as LatLngExpression, this.zoomLevel());
    this.selectedPharmacy.set(null);
    this.searchQuery.set('');
  }

  /**
   * Ajoute une pharmacie aux favoris (placeholder)
   */
  toggleFavorite(pharmacy: Pharmacy): void {
    // À implémenter avec le service favoris
    console.log('Toggle favorite:', pharmacy.id);
  }
}
