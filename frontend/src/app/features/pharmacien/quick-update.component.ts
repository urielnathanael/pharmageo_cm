// Nathanael Ketsiam — PharmaGeo CM — quick-update.component.ts
import { Component, OnInit, signal, inject } from '@angular/core';
import { RouterLink } from '@angular/router';
import { NgFor, NgIf } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ApiService } from '../../core/services/api.service';
import { ToastService } from '../../core/services/toast.service';
import { SkeletonLoaderComponent } from '../../shared/components/skeleton-loader/skeleton-loader.component';
import { HeaderComponent } from '../../layout/header/header.component';
import { FooterComponent } from '../../layout/footer/footer.component';

interface StockItem {
  id: string;
  medication_id: string;
  medication_name: string;
  quantity: number;
  price_fcfa: number;
  dirty?: boolean;
}

@Component({
  selector: 'app-quick-update',
  standalone: true,
  imports: [RouterLink, NgFor, NgIf, FormsModule, SkeletonLoaderComponent, HeaderComponent, FooterComponent],
  templateUrl: './quick-update.component.html',
  styleUrls: ['./quick-update.component.scss']
})
export class QuickUpdateComponent implements OnInit {
  private api = inject(ApiService);
  private toast = inject(ToastService);

  stocks = signal<StockItem[]>([]);
  loading = signal(true);
  saving = signal(false);

  ngOnInit(): void {
    this.api.get<StockItem[]>('/pharmacien/stocks').subscribe({
      next: res => { if (res.success) this.stocks.set(res.data); this.loading.set(false); },
      error: () => { this.loading.set(false); this.toast.error('Erreur de chargement des stocks'); }
    });
  }

  markDirty(item: StockItem): void {
    item.dirty = true;
  }

  setOutOfStock(item: StockItem): void {
    item.quantity = 0;
    item.dirty = true;
  }

  get dirtyItems() { return this.stocks().filter(s => s.dirty); }

  saveAll(): void {
    const dirty = this.dirtyItems;
    if (dirty.length === 0) { this.toast.info('Aucune modification à enregistrer'); return; }
    this.saving.set(true);
    this.api.patch<any>('/pharmacien/stocks/bulk', {
      updates: dirty.map(s => ({ stock_id: s.id, quantity: s.quantity, price_fcfa: s.price_fcfa }))
    }).subscribe({
      next: res => {
        if (res.success) {
          this.toast.success(`${dirty.length} stock(s) mis à jour avec succès`);
          this.stocks.update(list => list.map(s => ({ ...s, dirty: false })));
        } else {
          this.toast.error(res.message || 'Erreur lors de la sauvegarde');
        }
        this.saving.set(false);
      },
      error: () => { this.saving.set(false); this.toast.error('Erreur réseau — sauvegarde échouée'); }
    });
  }
}
