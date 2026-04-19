// Nathanael Ketsiam — PharmaGeo CM — search.component.ts (L99)
import {
  Component, OnInit, OnDestroy, AfterViewInit,
  signal, computed, inject, ChangeDetectionStrategy
} from '@angular/core';
import { NgClass, DecimalPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink, Router } from '@angular/router';
import {
  Subject, debounceTime, distinctUntilChanged, takeUntil, switchMap, of, catchError
} from 'rxjs';
import { SearchService }        from '../../core/services/search.service';
import { ToastService }         from '../../core/services/toast.service';
import {
  SearchResult, CAMEROON_CITIES, CameroonCity,
  MedicationCategory, AvailabilityFilter, SortOption
} from '../../core/models/pharmacy.model';
import { environment }          from '../../../environments/environment';
import { HeaderComponent }      from '../../layout/header/header.component';
import { FooterComponent }      from '../../layout/footer/footer.component';
import { SkeletonLoaderComponent }  from '../../shared/components/skeleton-loader/skeleton-loader.component';
import { EmptyStateComponent }      from '../../shared/components/empty-state/empty-state.component';

declare const L: any;

// ─── Constantes ────────────────────────────────────────────────────────────────

const FRESHNESS_MAP: Record<string, { label: string; key: string }> = {
  fresh:      { label: 'À jour',           key: 'fresh'      },
  stale:      { label: 'À confirmer',       key: 'stale'      },
  old:        { label: 'Données anciennes', key: 'old'        },
  unreliable: { label: 'Non fiable',        key: 'unreliable' },
};

const STATUS_MAP: Record<string, { label: string; cssKey: string }> = {
  available:  { label: 'DISPONIBLE',   cssKey: 'available'  },
  out:        { label: 'RUPTURE',      cssKey: 'out'        },
  order:      { label: 'SUR COMMANDE', cssKey: 'order'      },
};

const LEAFLET_CSS_URL    = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.css';
const LEAFLET_SCRIPT_URL = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.js';

const PAGE_SIZE = 9;

// ─── Types internes ─────────────────────────────────────────────────────────────

export type ViewMode = 'simple' | 'advanced';
export type UIState  = 'idle' | 'loading' | 'results' | 'empty' | 'error';

export interface AdvancedFilters {
  locationText: string;
  radius:       number;
  category:     MedicationCategory | '';
  availability: AvailabilityFilter | '';
  sortBy:       SortOption;
}

// ─── Composant ─────────────────────────────────────────────────────────────────

@Component({
  selector: 'app-search',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [
    NgClass, DecimalPipe, FormsModule,
    RouterLink, HeaderComponent, FooterComponent,
    SkeletonLoaderComponent, EmptyStateComponent
  ],
  templateUrl: './search.component.html',
  styleUrls:   ['./search.component.scss']
})
export class SearchComponent implements OnInit, AfterViewInit, OnDestroy {

  private readonly searchService = inject(SearchService);
  private readonly toast         = inject(ToastService);
  private readonly router        = inject(Router);
  private readonly destroy$      = new Subject<void>();
  private readonly queryInput$   = new Subject<string>();

  // ── State principal ──────────────────────────────────────────────────────────
  readonly viewMode          = signal<ViewMode>('simple');
  readonly uiState           = signal<UIState>('idle');
  readonly results           = signal<SearchResult[]>([]);
  readonly total             = signal(0);
  readonly currentPage       = signal(1);
  readonly errorMessage      = signal('');

  // ── Formulaire simple ────────────────────────────────────────────────────────
  query  = '';
  radius = 5;

  // ── Géolocalisation ──────────────────────────────────────────────────────────
  readonly userLat           = signal(environment.defaultLat);
  readonly userLng           = signal(environment.defaultLng);
  readonly gpsOk             = signal(false);
  readonly showLocationModal = signal(false);
  readonly cities            = CAMEROON_CITIES;
  readonly selectedCity      = signal<CameroonCity | null>(null);
  readonly selectedQuarter   = signal<{ name: string; lat: number; lng: number } | null>(null);

  // ── Recherche avancée ────────────────────────────────────────────────────────
  readonly advancedFilters = signal<AdvancedFilters>({
    locationText: '',
    radius:       25,
    category:     '',
    availability: 'available',
    sortBy:       'distance',
  });

  readonly categories: { value: MedicationCategory | ''; label: string }[] = [
    { value: '',              label: 'Toutes catégories'  },
    { value: 'antibiotique',  label: 'Antibiotique'       },
    { value: 'analgesique',   label: 'Analgésique'        },
    { value: 'antiinflammatoire', label: 'Anti-inflammatoire' },
    { value: 'antipaludeen',  label: 'Antipaludéen'       },
    { value: 'antihypertenseur', label: 'Antihypertenseur' },
    { value: 'vitamines',     label: 'Vitamines'          },
    { value: 'autre',         label: 'Autre'              },
  ];

  readonly availabilityOptions: { value: AvailabilityFilter | ''; label: string }[] = [
    { value: '',          label: 'Toutes disponibilités'    },
    { value: 'available', label: 'Disponible immédiatement' },
    { value: 'order',     label: 'Sur commande (24h)'       },
    { value: 'out',       label: 'Rupture uniquement'        },
  ];

  readonly radiusOptions = [5, 10, 25, 50];

  readonly sortOptions: { value: SortOption; label: string }[] = [
    { value: 'distance',  label: 'Distance'  },
    { value: 'price',     label: 'Prix'       },
    { value: 'freshness', label: 'Fraîcheur'  },
  ];

  // ── Computed ─────────────────────────────────────────────────────────────────
  readonly totalPages = computed(() => Math.ceil(this.total() / PAGE_SIZE));
  readonly hasResults = computed(() => this.results().length > 0);
  readonly inStock    = computed(() => this.results().filter(r => r.quantity > 0));
  readonly outOfStock = computed(() => this.results().filter(r => r.quantity === 0));
  readonly isLoading  = computed(() => this.uiState() === 'loading');
  readonly isAdvanced = computed(() => this.viewMode() === 'advanced');

  readonly networkCount = signal<number>(47); // injecté depuis le header/service réseau

  // ── Carte Leaflet ────────────────────────────────────────────────────────────
  private map:     any;
  private markers: any[] = [];

  // ────────────────────────────────────────────────────────────────────────────
  // Lifecycle
  // ────────────────────────────────────────────────────────────────────────────

  ngOnInit(): void {
    this.requestGps();
    this.setupQueryDebounce();
  }

  ngAfterViewInit(): void {
    setTimeout(() => this.initMap(), 150);
  }

  ngOnDestroy(): void {
    this.destroy$.next();
    this.destroy$.complete();
    this.map?.remove();
  }

  // ────────────────────────────────────────────────────────────────────────────
  // Debounce query (suggestions auto)
  // ────────────────────────────────────────────────────────────────────────────

  private setupQueryDebounce(): void {
    this.queryInput$
      .pipe(
        debounceTime(300),
        distinctUntilChanged(),
        takeUntil(this.destroy$),
        switchMap(q => {
          if (!q.trim() || q.length < 2) return of(null);
          return this.searchService
            .getSuggestions(q)
            .pipe(catchError(() => of(null)));
        })
      )
      .subscribe(suggestions => {
        if (suggestions) this.suggestions.set(suggestions);
        else this.suggestions.set([]);
      });
  }

  readonly suggestions = signal<string[]>([]);

  onQueryInput(value: string): void {
    this.query = value;
    this.queryInput$.next(value);
  }

  selectSuggestion(s: string): void {
    this.query = s;
    this.suggestions.set([]);
    this.search();
  }

  // ────────────────────────────────────────────────────────────────────────────
  // Géolocalisation
  // ────────────────────────────────────────────────────────────────────────────

  requestGps(): void {
    this.searchService.getUserPosition()
      .then(pos => {
        this.userLat.set(pos.lat);
        this.userLng.set(pos.lng);
        this.gpsOk.set(true);
        this.map?.setView([pos.lat, pos.lng], 14);
      })
      .catch(() => this.showLocationModal.set(true));
  }

  selectCity(city: CameroonCity): void {
    this.selectedCity.set(city);
    this.selectedQuarter.set(null);
  }

  confirmLocation(): void {
    const quarter = this.selectedQuarter();
    const city    = this.selectedCity();
    if (quarter)     { this.userLat.set(quarter.lat); this.userLng.set(quarter.lng); }
    else if (city)   { this.userLat.set(city.lat);    this.userLng.set(city.lng);    }
    this.showLocationModal.set(false);
    this.map?.setView([this.userLat(), this.userLng()], 13);
  }

  // ────────────────────────────────────────────────────────────────────────────
  // Recherche simple
  // ────────────────────────────────────────────────────────────────────────────

  search(): void {
    if (!this.query.trim()) {
      this.toast.warning('Saisissez un médicament à rechercher');
      return;
    }
    this.suggestions.set([]);
    this.currentPage.set(1);
    this._executeSearch();
  }

  private _executeSearch(): void {
    this.uiState.set('loading');

    this.searchService
      .searchMedications(this.query, this.userLat(), this.userLng(), this.radius, this.currentPage())
      .pipe(
        takeUntil(this.destroy$),
        catchError(err => {
          const cached = this.searchService.getOfflineResults(this.query);
          if (cached) {
            this.results.set(cached.data?.results ?? []);
            this.total.set(cached.data?.total ?? 0);
            this.uiState.set(this.results().length ? 'results' : 'empty');
            this.toast.info('Résultats depuis le cache hors ligne');
          } else {
            this.uiState.set('error');
            this.errorMessage.set('Impossible de joindre le serveur. Vérifiez votre connexion.');
          }
          return of(null);
        })
      )
      .subscribe(res => {
        if (!res) return;
        if (res.success) {
          this.results.set(res.data.results ?? []);
          this.total.set(res.data.total ?? 0);
          this.uiState.set(this.results().length ? 'results' : 'empty');
          this.updateMapMarkers();
        } else {
          this.uiState.set('error');
          this.errorMessage.set(res.message ?? 'Erreur lors de la recherche.');
        }
      });
  }

  // ────────────────────────────────────────────────────────────────────────────
  // Recherche avancée
  // ────────────────────────────────────────────────────────────────────────────

  searchAdvanced(): void {
    const f = this.advancedFilters();
    if (!this.query.trim() && !f.locationText.trim()) {
      this.toast.warning('Renseignez au moins un critère de recherche');
      return;
    }
    this.currentPage.set(1);
    this.uiState.set('loading');

    this.searchService
      .searchAdvanced({
        q:            this.query,
        lat:          this.userLat(),
        lng:          this.userLng(),
        radius:       f.radius,
        category:     f.category || undefined,
        availability: f.availability || undefined,
        sortBy:       f.sortBy,
        page:         this.currentPage(),
        limit:        PAGE_SIZE,
      })
      .pipe(
        takeUntil(this.destroy$),
        catchError(() => {
          this.uiState.set('error');
          this.errorMessage.set('Erreur réseau lors de la recherche avancée.');
          return of(null);
        })
      )
      .subscribe(res => {
        if (!res) return;
        if (res.success) {
          this.results.set(res.data.results ?? []);
          this.total.set(res.data.total ?? 0);
          this.uiState.set(this.results().length ? 'results' : 'empty');
          this.updateMapMarkers();
        } else {
          this.uiState.set('error');
          this.errorMessage.set(res.message ?? 'Erreur serveur.');
        }
      });
  }

  // ────────────────────────────────────────────────────────────────────────────
  // Pagination
  // ────────────────────────────────────────────────────────────────────────────

  goToPage(page: number): void {
    if (page < 1 || page > this.totalPages()) return;
    this.currentPage.set(page);
    if (this.isAdvanced()) this.searchAdvanced();
    else this._executeSearch();
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  get pageNumbers(): number[] {
    const total  = this.totalPages();
    const current = this.currentPage();
    const delta  = 2;
    const pages: number[] = [];
    for (let i = Math.max(1, current - delta); i <= Math.min(total, current + delta); i++) {
      pages.push(i);
    }
    return pages;
  }

  // ────────────────────────────────────────────────────────────────────────────
  // Switch view mode
  // ────────────────────────────────────────────────────────────────────────────

  switchMode(mode: ViewMode): void {
    this.viewMode.set(mode);
    this.uiState.set('idle');
    this.results.set([]);
    this.total.set(0);
  }

  // ────────────────────────────────────────────────────────────────────────────
  // Patch advanced filters
  // ────────────────────────────────────────────────────────────────────────────

  patchFilter<K extends keyof AdvancedFilters>(key: K, value: AdvancedFilters[K]): void {
    this.advancedFilters.update(f => ({ ...f, [key]: value }));
  }

  // ────────────────────────────────────────────────────────────────────────────
  // Carte Leaflet
  // ────────────────────────────────────────────────────────────────────────────

  private async loadLeaflet(): Promise<void> {
    if (typeof L !== 'undefined') return;
    return new Promise(resolve => {
      const link    = document.createElement('link');
      link.rel      = 'stylesheet';
      link.href     = LEAFLET_CSS_URL;
      document.head.appendChild(link);

      const script    = document.createElement('script');
      script.src      = LEAFLET_SCRIPT_URL;
      script.onload   = () => resolve();
      document.head.appendChild(script);
    });
  }

  private async initMap(): Promise<void> {
    await this.loadLeaflet();
    if (this.map) return;
    this.map = L.map('search-map').setView([this.userLat(), this.userLng()], 13);
    L.tileLayer(environment.mapTileUrl, {
      attribution: '© OpenStreetMap contributors',
      maxZoom: 18
    }).addTo(this.map);
    this.addUserMarker();
  }

  private addUserMarker(): void {
    if (!this.map) return;
    const icon = L.divIcon({
      className: '',
      html: `<span class="material-symbols-outlined" style="font-size:28px;color:var(--color-primary)">my_location</span>`,
      iconSize: [28, 28]
    });
    L.marker([this.userLat(), this.userLng()], { icon })
      .addTo(this.map)
      .bindPopup('Votre position');
  }

  private updateMapMarkers(): void {
    if (!this.map) return;
    this.markers.forEach(m => m.remove());
    this.markers = [];

    this.results().forEach(r => {
      const status    = this.getStatus(r);
      const iconColor = status === 'available' ? 'var(--color-primary)'
                      : status === 'order'     ? 'var(--color-warning)'
                      :                          'var(--color-danger)';
      const iconName  = status === 'available' ? 'local_pharmacy'
                      : status === 'order'     ? 'schedule'
                      :                          'block';
      const icon = L.divIcon({
        className: '',
        html: `<span class="material-symbols-outlined" style="font-size:24px;color:${iconColor}">${iconName}</span>`,
        iconSize: [24, 24]
      });
      const popup = `
        <strong style="color:#e2e2e6">${r.pharmacy.name}</strong><br>
        <span style="color:#bbcac1">${r.medication.name}</span><br>
        ${r.quantity > 0 ? `<span style="color:var(--color-primary);font-weight:600">${r.price_fcfa.toLocaleString('fr-FR')} FCFA</span><br>` : ''}
        <a href="${this.whatsappUrl(r)}" target="_blank" style="color:var(--color-primary)">WhatsApp →</a>
      `;
      this.markers.push(
        L.marker([r.pharmacy.latitude, r.pharmacy.longitude], { icon })
          .addTo(this.map)
          .bindPopup(popup)
      );
    });

    if (this.results().length > 0) {
      const first = this.results()[0];
      this.map.setView([first.pharmacy.latitude, first.pharmacy.longitude], 14);
    }
  }

  // ────────────────────────────────────────────────────────────────────────────
  // Helpers template
  // ────────────────────────────────────────────────────────────────────────────

  getStatus(r: SearchResult): 'available' | 'out' | 'order' {
    if (r.quantity > 0)    return 'available';
    if (r.on_order)        return 'order';
    return 'out';
  }

  statusLabel(r: SearchResult): string {
    return STATUS_MAP[this.getStatus(r)]?.label ?? 'INCONNU';
  }

  statusCssKey(r: SearchResult): string {
    return STATUS_MAP[this.getStatus(r)]?.cssKey ?? 'out';
  }

  freshnessBadge(freshness: string): { label: string; key: string } {
    return FRESHNESS_MAP[freshness] ?? { label: freshness, key: 'old' };
  }

  freshnessKey(freshness: string): string {
    return FRESHNESS_MAP[freshness]?.key ?? 'old';
  }

  syncLabel(r: SearchResult): string {
    if (!r.updated_at) return 'Jamais synchronisé';
    const diffMs  = Date.now() - new Date(r.updated_at).getTime();
    const diffMin = Math.floor(diffMs / 60_000);
    if (diffMin < 1)  return 'À l\'instant';
    if (diffMin < 60) return `Sync il y a ${diffMin} min`;
    const diffH = Math.floor(diffMin / 60);
    if (diffH < 24)   return `Sync il y a ${diffH}h`;
    return `Sync il y a ${Math.floor(diffH / 24)}j`;
  }

  whatsappUrl(r: SearchResult): string {
    const phone   = (r.pharmacy.phone ?? '').replace('+', '');
    const message = encodeURIComponent(`Bonjour, avez-vous du ${r.medication.name} en stock ?`);
    return `${environment.whatsappBaseUrl}${phone}?text=${message}`;
  }

  mapsUrl(r: SearchResult): string {
    return `https://www.google.com/maps/dir/?api=1&destination=${r.pharmacy.latitude},${r.pharmacy.longitude}`;
  }

  trafficUrl(r: SearchResult): string {
    return [
      'https://www.google.com/maps/dir/?api=1',
      `&origin=${this.userLat()},${this.userLng()}`,
      `&destination=${r.pharmacy.latitude},${r.pharmacy.longitude}`,
      '&travelmode=driving&traffic_model=best_guess',
    ].join('');
  }

  openMap(): void {
    this.router.navigate(['/map']);
  }

  trackById(_: number, r: SearchResult): number {
    return r.id;
  }

  skeletonItems = Array(6).fill(0);
}
