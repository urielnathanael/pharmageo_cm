import {
  Component,
  Input,
  Output,
  EventEmitter,
  OnInit,
  OnDestroy,
  signal,
  ViewChild,
  ElementRef,
} from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpClientModule } from '@angular/common/http';
import {
  Subject,
  takeUntil,
  startWith,
  debounceTime,
  distinctUntilChanged,
} from 'rxjs';
import L, { Map } from 'leaflet';

import { Pharmacy, MedicationStock } from '../../core/services/pharmacy.service';
import { PharmacyService } from '../../core/services/pharmacy.service';
import { ReservationService } from '../../core/services/reservation.service';

interface Tab {
  key: string;
  label: string;
}

@Component({
  selector: 'app-pharmacy-detail-modal',
  standalone: true,
  imports: [CommonModule, FormsModule, HttpClientModule],
  templateUrl: './pharmacy-detail-modal.component.html',
  styleUrls: ['./pharmacy-detail-modal.component.scss'],
})
export class PharmacyDetailModalComponent implements OnInit, OnDestroy {
  @Input() pharmacy: Pharmacy | null = null;
  @Output() close = new EventEmitter<void>();
  @Output() centerMap = new EventEmitter<Pharmacy>();
  @ViewChild('miniMapContainer') miniMapContainer!: ElementRef<HTMLDivElement>;

  private destroy$ = new Subject<void>();
  private miniMap!: Map;
  private searchSubject$ = new Subject<string>();

  // Signals
  activeTab = signal<string>('pharmacies');
  isLoading = signal(false);
  errorMessage = signal<string | null>(null);
  stock = signal<MedicationStock[]>([]);
  searchQuery = signal('');
  selectedMedication = signal<MedicationStock | null>(null);
  reservationQuantity = signal(1);
  isReservationLoading = signal(false);
  activeNetworkCount = signal(0);
  successMessage = signal<string | null>(null);

  tabs: Tab[] = [
    { key: 'recherche', label: 'Recherche' },
    { key: 'pharmacies', label: 'Pharmacies' },
    { key: 'ordonnances', label: 'Ordonnances' },
    { key: 'compte', label: 'Mon compte' },
  ];

  constructor(
    private pharmacyService: PharmacyService,
    private reservationService: ReservationService
  ) {}

  ngOnInit(): void {
    this.setupSearch();
    this.setupReservationMessages();
  }

  ngOnDestroy(): void {
    this.destroy$.next();
    this.destroy$.complete();
    if (this.miniMap) {
      this.miniMap.remove();
    }
  }

  /**
   * Charge les détails de la pharmacie
   */
  loadPharmacyDetail(pharmacyId: string): void {
    this.isLoading.set(true);
    this.errorMessage.set(null);

    this.pharmacyService
      .getPharmacyDetail(pharmacyId)
      .pipe(takeUntil(this.destroy$))
      .subscribe({
        next: (data: any) => {
          this.stock.set(data.stock || []);
          this.activeNetworkCount.set(data.activeNetworkCount || 0);
          this.isLoading.set(false);
          setTimeout(() => this.initializeMiniMap(data.latitude, data.longitude), 100);
        },
        error: (err: any) => {
          this.errorMessage.set(err?.message || 'Erreur du chargement');
          this.isLoading.set(false);
        },
      });
  }

  /**
   * Configure la recherche de médicaments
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
        if (query.length > 0 && this.pharmacy) {
          this.searchMedications(query);
        }
      });
  }

  /**
   * Déclenche la recherche
   */
  onSearchInput(event: Event): void {
    const value = (event.target as HTMLInputElement).value;
    this.searchSubject$.next(value);
  }

  /**
   * Recherche les médicaments dans la pharmacie
   */
  private searchMedications(query: string): void {
    if (!this.pharmacy) return;

    this.isLoading.set(true);
    this.pharmacyService
      .searchMedicationInPharmacy(this.pharmacy.id, query)
      .pipe(takeUntil(this.destroy$))
      .subscribe({
        next: (medications: any[]) => {
          this.stock.set(medications);
          this.isLoading.set(false);
        },
        error: (err: unknown) => {
          this.errorMessage.set('Erreur de recherche');
          this.isLoading.set(false);
        },
      });
  }

  /**
   * Initialise la mini-carte
   */
  private initializeMiniMap(latitude: number, longitude: number): void {
    if (!this.miniMapContainer) return;

    if (this.miniMap) {
      this.miniMap.remove();
    }

    this.miniMap = L.map(this.miniMapContainer.nativeElement, {
      center: [latitude, longitude],
      zoom: 14,
      scrollWheelZoom: false,
      dragging: false,
      zoomControl: false,
      attributionControl: false,
    });

    L.tileLayer('https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png', {
      subdomains: 'abcd',
      maxZoom: 19,
    }).addTo(this.miniMap);

    const icon = L.divIcon({
      html: `
        <svg width="32" height="32" viewBox="0 0 32 32" xmlns="http://www.w3.org/2000/svg">
          <circle cx="16" cy="16" r="12" fill="#1dd1a1" opacity="0.2"/>
          <circle cx="16" cy="16" r="8" fill="#1dd1a1"/>
          <circle cx="16" cy="16" r="4" fill="white"/>
        </svg>
      `,
      className: 'pharmacy-mini-marker',
      iconSize: L.point(32, 32),
      iconAnchor: L.point(16, 16),
    });

    L.marker([latitude, longitude], { icon }).addTo(this.miniMap);
  }

  /**
   * Sélectionne un médicament pour réservation
   */
  selectMedicationForReservation(medication: MedicationStock): void {
    this.selectedMedication.set(medication);
    this.reservationQuantity.set(1);
  }

  /**
   * Augmente la quantité
   */
  incrementQuantity(): void {
    const med = this.selectedMedication();
    if (!med) return;
    if (this.reservationQuantity() < med.availableQuantity) {
      this.reservationQuantity.update((q) => q + 1);
    }
  }

  /**
   * Diminue la quantité
   */
  decrementQuantity(): void {
    if (this.reservationQuantity() > 1) {
      this.reservationQuantity.update((q) => q - 1);
    }
  }

  /**
   * Envoie une réservation
   */
  submitReservation(): void {
    if (!this.pharmacy || !this.selectedMedication()) return;

    this.isReservationLoading.set(true);
    this.errorMessage.set(null);
    this.successMessage.set(null);

    this.reservationService
      .createReservation({
        pharmacyId: this.pharmacy.id,
        medicationId: this.selectedMedication()!.id,
        quantity: this.reservationQuantity(),
      })
      .pipe(takeUntil(this.destroy$))
      .subscribe({
        next: (reservation: any) => {
          this.successMessage.set('Réservation créée avec succès !');
          this.isReservationLoading.set(false);
          this.selectedMedication.set(null);
          setTimeout(() => {
            this.close.emit();
          }, 1500);
        },
        error: (err: any) => {
          this.errorMessage.set(err?.message || 'Erreur de réservation');
          this.isReservationLoading.set(false);
        },
      });
  }

  /**
   * Configure les messages de réservation
   */
  private setupReservationMessages(): void {
    this.reservationService.successMessage
      .pipe(takeUntil(this.destroy$))
      .subscribe((msg: string | null) => {
        if (msg) this.successMessage.set(msg);
      });

    this.reservationService.error
      .pipe(takeUntil(this.destroy$))
      .subscribe((msg: string | null) => {
        if (msg) this.errorMessage.set(msg);
      });
  }

  /**
   * Retourne le badge de couleur pour la quantité disponible
   */
  getQuantityBadgeClass(available: number): string {
    if (available > 10) return 'available-high';
    if (available > 3) return 'available-medium';
    if (available > 0) return 'available-low';
    return 'available-none';
  }

  /**
   * Retourne le texte de quantité
   */
  getQuantityText(available: number): string {
    if (available === 0) return '0 dispo.';
    return `${available} dispo.`;
  }

  /**
   * Change d'onglet
   */
  selectTab(tabKey: string): void {
    this.activeTab.set(tabKey);
  }

  /**
   * Centre la carte sur la pharmacie
   */
  centerMapOnPharmacy(): void {
    if (this.pharmacy) {
      this.centerMap.emit(this.pharmacy);
    }
  }

  /**
   * Ferme la modal
   */
  closeModal(): void {
    this.close.emit();
  }
}
