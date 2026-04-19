// Nathanael Ketsiam — PharmaGeo CM — stocks.component.ts
import { Component, OnInit, signal, inject } from '@angular/core';
import { RouterLink } from '@angular/router';
import { NgFor, NgIf, NgClass, DatePipe, DecimalPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { debounceTime, Subject, distinctUntilChanged } from 'rxjs';
import { ApiService } from '../../core/services/api.service';
import { ToastService } from '../../core/services/toast.service';
import { Stock } from '../../core/models/pharmacy.model';
import { SkeletonLoaderComponent } from '../../shared/components/skeleton-loader/skeleton-loader.component';
import { EmptyStateComponent } from '../../shared/components/empty-state/empty-state.component';
import { HeaderComponent } from '../../layout/header/header.component';
import { FooterComponent } from '../../layout/footer/footer.component';

@Component({
  selector: 'app-stocks', standalone: true,
  imports: [RouterLink, NgFor, NgIf, NgClass, FormsModule, DatePipe, DecimalPipe,
    SkeletonLoaderComponent, EmptyStateComponent, HeaderComponent, FooterComponent],
  template: `
    <app-header></app-header>
    <main class="page-container">
      <div class="page-header">
        <div>
          <h1>💊 Mes Stocks</h1>
          <p class="subtitle">{{ total() }} médicament(s) dans votre inventaire</p>
        </div>
        <div class="page-actions">
          <a routerLink="/pharmacien/stocks/quick" class="btn btn-success">⚡ Mise à jour rapide</a>
          <a routerLink="/pharmacien/import-csv" class="btn btn-secondary">📥 Importer CSV</a>
        </div>
      </div>

      <!-- Filtres -->
      <div class="filters-bar">
        <input class="filter-input filter-input--wide" type="text" placeholder="🔍 Rechercher un médicament..."
               [(ngModel)]="searchQuery" (ngModelChange)="onSearch($event)" />
        <select class="filter-input" [(ngModel)]="statusFilter" (change)="load()">
          <option value="">Tous les statuts</option>
          <option value="in_stock">En stock</option>
          <option value="out_of_stock">En rupture</option>
        </select>
        <button class="btn btn-ghost" (click)="resetFilters()">🔄 Réinitialiser</button>
      </div>

      <app-skeleton-loader *ngIf="loading()" variant="table" [count]="8"></app-skeleton-loader>
      <app-empty-state *ngIf="!loading() && stocks().length === 0"
        icon="💊" title="Aucun médicament"
        message="Votre inventaire est vide. Importez vos stocks via CSV ou ajoutez-les manuellement."
        ctaLabel="Importer CSV" (ctaClick)="null">
      </app-empty-state>

      <div class="table-wrapper" *ngIf="!loading() && stocks().length > 0">
        <table class="data-table">
          <thead>
            <tr><th>Médicament</th><th>Quantité</th><th>Prix FCFA</th><th class="hide-mobile">Dernière mise à jour</th><th>Statut</th><th>Actions</th></tr>
          </thead>
          <tbody>
            <tr *ngFor="let s of stocks()" [class.row-out]="s.quantity === 0">
              <td class="med-cell">{{ s.medication.name }}</td>
              <td><strong [class.text-red]="s.quantity === 0">{{ s.quantity }}</strong></td>
              <td>{{ s.price_fcfa | number }} F</td>
              <td class="hide-mobile">{{ s.updated_at | date:'dd/MM/yy HH:mm' }}</td>
              <td>
                <span class="badge" [ngClass]="s.quantity > 0 ? 'badge--green' : 'badge--red'">
                  {{ s.quantity > 0 ? 'En stock' : 'Rupture' }}
                </span>
              </td>
              <td>
                <button class="btn-icon" (click)="quickEdit(s)" title="Modifier">✏️</button>
                <button class="btn-icon btn-icon--danger" (click)="setZero(s)" title="Rupture">❌</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </main>
    <app-footer></app-footer>
  `,
  styles: [`
    .page-container{max-width:1200px;margin:0 auto;padding:1.5rem 1rem}
    .page-header{display:flex;align-items:flex-start;justify-content:space-between;gap:1rem;margin-bottom:1.5rem;flex-wrap:wrap;h1{font-size:1.5rem;font-weight:700;margin:0}}
    .subtitle{color:#6b7280;font-size:.9rem;margin:.25rem 0 0}
    .page-actions{display:flex;gap:.5rem;flex-wrap:wrap}
    .filters-bar{display:flex;gap:.75rem;flex-wrap:wrap;margin-bottom:1.25rem}
    .filter-input{height:44px;padding:0 .75rem;border:1px solid #d1d5db;border-radius:8px;font-size:.95rem}.filter-input--wide{flex:1;min-width:200px}
    .table-wrapper{overflow-x:auto}
    .data-table{width:100%;border-collapse:collapse;background:#fff;border-radius:12px;overflow:hidden;box-shadow:0 1px 4px rgba(0,0,0,.08);
      th{background:#f9fafb;padding:.875rem 1rem;text-align:left;font-size:.8rem;font-weight:600;text-transform:uppercase;color:#6b7280;border-bottom:1px solid #e5e7eb}
      td{padding:.875rem 1rem;border-bottom:1px solid #f3f4f6;vertical-align:middle}
      tr:last-child td{border-bottom:none}tr:hover td{background:#f9fafb}}
    .row-out td{opacity:.7}
    .med-cell{font-weight:600}
    .text-red{color:#dc2626}
    .badge{display:inline-block;padding:3px 10px;border-radius:9999px;font-size:.75rem;font-weight:600;
      .badge--green{background:#dcfce7;color:#15803d}.badge--red{background:#fee2e2;color:#b91c1c}}
    .btn-icon{background:none;border:1px solid #e5e7eb;border-radius:6px;padding:.3rem .5rem;cursor:pointer;font-size:1rem;min-height:36px;margin-right:.25rem}.btn-icon--danger{border-color:#fca5a5}.btn-icon:hover{background:#f3f4f6}
    .btn{min-height:44px;padding:0 1rem;border-radius:8px;border:none;cursor:pointer;font-size:.9rem;font-weight:500;text-decoration:none;display:inline-flex;align-items:center;
      .btn-success{background:#16a34a;color:#fff}.btn-secondary{background:#f3f4f6;color:#374151;border:1px solid #d1d5db}.btn-ghost{background:none;color:#6b7280}}
    @media(max-width:768px){.hide-mobile{display:none}}
  `]
})
export class StocksComponent implements OnInit {
  private api = inject(ApiService);
  private toast = inject(ToastService);

  stocks = signal<Stock[]>([]);
  total = signal(0);
  loading = signal(true);
  searchQuery = '';
  statusFilter = '';
  private search$ = new Subject<string>();

  ngOnInit(): void {
    this.load();
    this.search$.pipe(debounceTime(300), distinctUntilChanged()).subscribe(() => this.load());
  }

  load(): void {
    this.loading.set(true);
    this.api.get<Stock[]>('/pharmacien/stocks', { search: this.searchQuery, status: this.statusFilter }).subscribe({
      next: res => { if (res.success) { this.stocks.set(res.data); this.total.set(res.total ?? res.data.length); } this.loading.set(false); },
      error: () => { this.loading.set(false); this.toast.error('Erreur de chargement'); }
    });
  }

  onSearch(q: string) { this.search$.next(q); }
  resetFilters() { this.searchQuery = ''; this.statusFilter = ''; this.load(); }

  quickEdit(s: Stock): void {
    const qty = prompt(`Nouvelle quantité pour ${s.medication.name} :`, String(s.quantity));
    if (qty === null) return;
    const q = parseInt(qty, 10);
    if (isNaN(q) || q < 0) { this.toast.error('Quantité invalide'); return; }
    this.api.patch(`/pharmacien/stocks/${s.id}`, { quantity: q }).subscribe({
      next: () => { this.toast.success('Stock mis à jour'); this.load(); },
      error: () => this.toast.error('Erreur lors de la mise à jour')
    });
  }

  setZero(s: Stock): void {
    if (!confirm(`Marquer "${s.medication.name}" en rupture de stock ?`)) return;
    this.api.patch(`/pharmacien/stocks/${s.id}`, { quantity: 0 }).subscribe({
      next: () => { this.toast.success('Rupture de stock enregistrée'); this.load(); },
      error: () => this.toast.error('Erreur lors de la mise à jour')
    });
  }
}
