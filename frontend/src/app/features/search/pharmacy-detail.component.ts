// Nathanael Ketsiam — PharmaGeo CM — pharmacy-detail.component.ts
import { Component, OnInit, signal, inject } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { NgFor, NgIf, DecimalPipe } from '@angular/common';
import { ApiService } from '../../core/services/api.service';
import { Pharmacy, Stock } from '../../core/models/pharmacy.model';
import { environment } from '../../../environments/environment';
import { HeaderComponent } from '../../layout/header/header.component';
import { FooterComponent } from '../../layout/footer/footer.component';
import { SkeletonLoaderComponent } from '../../shared/components/skeleton-loader/skeleton-loader.component';

@Component({
  selector: 'app-pharmacy-detail', standalone: true,
  imports: [RouterLink, NgFor, NgIf, DecimalPipe, HeaderComponent, FooterComponent, SkeletonLoaderComponent],
  template: `
    <app-header></app-header>
    <main class="page-container">
      <a routerLink="/search" class="back-link">← Retour aux résultats</a>
      <app-skeleton-loader *ngIf="loading()" variant="card"></app-skeleton-loader>
      <ng-container *ngIf="!loading() && pharmacy()">
        <div class="pharmacy-hero">
          <div class="pharmacy-info">
            <h1>{{ pharmacy()!.name }}
              <span *ngIf="pharmacy()!.is_verified" title="Vérifiée">✅</span>
              <span *ngIf="!pharmacy()!.is_verified" title="Non vérifiée">⚠️</span>
            </h1>
            <p>📍 {{ pharmacy()!.address }}, {{ pharmacy()!.quarter ? pharmacy()!.quarter + ', ' : '' }}{{ pharmacy()!.city }}</p>
          </div>
          <div class="pharmacy-actions">
            <a [href]="'tel:' + pharmacy()!.phone" class="btn-action btn-action--call">📞 Appeler</a>
            <a *ngIf="pharmacy()!.whatsapp_number" [href]="waUrl()" target="_blank" class="btn-action btn-action--wa">💬 WhatsApp</a>
            <a [href]="mapsUrl()" target="_blank" class="btn-action btn-action--maps">📍 Y aller</a>
          </div>
        </div>

        <div class="stocks-section">
          <h2>💊 Stocks disponibles</h2>
          <div class="stocks-grid">
            <div *ngFor="let s of stocks()" class="stock-item" [class.stock-item--out]="s.quantity === 0">
              <span class="stock-name">{{ s.medication.name }}</span>
              <span class="stock-qty" [class.text-red]="s.quantity === 0">{{ s.quantity > 0 ? s.quantity + ' unités' : 'Rupture' }}</span>
              <span class="stock-price" *ngIf="s.quantity > 0">{{ s.price_fcfa | number }} FCFA</span>
            </div>
          </div>
        </div>
        <p class="disclaimer">⚠️ Les données de stock sont fournies par la pharmacie et peuvent varier. Appelez avant de vous déplacer.</p>
      </ng-container>
    </main>
    <app-footer></app-footer>
  `,
  styles: [`.page-container{max-width:900px;margin:0 auto;padding:1.5rem 1rem}.back-link{color:#2563eb;text-decoration:none;font-size:.9rem;display:inline-block;margin-bottom:1rem}.pharmacy-hero{background:#fff;border-radius:12px;padding:1.5rem;box-shadow:0 1px 4px rgba(0,0,0,.08);margin-bottom:1.5rem;display:flex;align-items:flex-start;justify-content:space-between;gap:1rem;flex-wrap:wrap}h1{font-size:1.4rem;font-weight:700;margin:0 0 .5rem}p{color:#6b7280;margin:0;font-size:.9rem}.pharmacy-actions{display:flex;gap:.5rem;flex-wrap:wrap}.btn-action{min-height:48px;padding:0 1rem;border-radius:8px;text-decoration:none;font-size:.9rem;font-weight:600;display:flex;align-items:center}.btn-action--call{background:#eff6ff;color:#2563eb}.btn-action--wa{background:#dcfce7;color:#15803d}.btn-action--maps{background:#fef3c7;color:#92400e}.stocks-section{background:#fff;border-radius:12px;padding:1.5rem;box-shadow:0 1px 4px rgba(0,0,0,.08);margin-bottom:1rem;h2{font-size:1.1rem;font-weight:700;margin:0 0 1rem}}.stocks-grid{display:flex;flex-direction:column;gap:.5rem}.stock-item{display:flex;align-items:center;gap:1rem;padding:.875rem 1rem;border-radius:8px;border:1px solid #e5e7eb}.stock-item--out{opacity:.6}.stock-name{flex:1;font-weight:500}.stock-qty{font-weight:700}.text-red{color:#dc2626}.stock-price{color:#16a34a;font-weight:600}.disclaimer{color:#9ca3af;font-size:.8rem;font-style:italic;margin-top:1rem}`]
})
export class PharmacyDetailComponent implements OnInit {
  private route = inject(ActivatedRoute); private api = inject(ApiService);
  pharmacy = signal<Pharmacy | null>(null); stocks = signal<Stock[]>([]); loading = signal(true);

  ngOnInit(): void {
    const id = this.route.snapshot.params['id'];
    this.api.get<{ pharmacy: Pharmacy; stocks: Stock[] }>(`/pharmacies/${id}`).subscribe({
      next: res => { if (res.success) { this.pharmacy.set(res.data.pharmacy); this.stocks.set(res.data.stocks); } this.loading.set(false); },
      error: () => this.loading.set(false)
    });
  }
  waUrl(): string { const p = this.pharmacy(); return `${environment.whatsappBaseUrl}${(p?.whatsapp_number ?? p?.phone ?? '').replace('+', '')}`; }
  mapsUrl(): string { const p = this.pharmacy(); return `https://www.google.com/maps/dir/?api=1&destination=${p?.latitude},${p?.longitude}`; }
}
