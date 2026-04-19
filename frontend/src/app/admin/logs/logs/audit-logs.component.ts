// Nathanael Ketsiam — PharmaGeo CM — audit-logs.component.ts
// FIX v5.1 :
//   • Backend retourne { logs: [...], total, page, pages } — pas un tableau direct
//   • this.logs.set(res.data) → this.logs.set((res.data as any).logs ?? [])
//   • Pagination ajoutée
//   • Filtre table_name mappé au bon paramètre backend (table_name, pas "table")
import { Component, OnInit, signal, inject } from '@angular/core';
import { NgFor, NgIf, DatePipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ApiService } from '../../core/services/api.service';
import { ToastService } from '../../core/services/toast.service';
import { AuditLog } from '../../core/models/user.model';
import { SkeletonLoaderComponent } from '../../shared/components/skeleton-loader/skeleton-loader.component';
import { HeaderComponent } from '../../layout/header/header.component';
import { FooterComponent } from '../../layout/footer/footer.component';

@Component({
  selector: 'app-audit-logs',
  standalone: true,
  imports: [NgFor, NgIf, DatePipe, FormsModule, SkeletonLoaderComponent, HeaderComponent, FooterComponent],
  template: `
    <app-header></app-header>
    <main class="page-container">

      <div class="page-header">
        <div>
          <h1>🔍 Journal d'Audit</h1>
          <p class="page-subtitle">{{ total() }} entrée(s) — Super Admin uniquement</p>
        </div>
        <div class="page-actions">
          <span class="badge badge--purple">SUPER ADMIN</span>
        </div>
      </div>

      <!-- Filtres -->
      <div class="filters-bar">
        <input class="filter-input" placeholder="Action (LOGIN, CREATE...)" [(ngModel)]="filters.action" (keyup.enter)="load()" />
        <input class="filter-input" placeholder="Table (users, pharmacies...)" [(ngModel)]="filters.table_name" (keyup.enter)="load()" />
        <input class="filter-input" type="date" [(ngModel)]="filters.date_from" (change)="load()" title="Date de début" />
        <input class="filter-input" type="date" [(ngModel)]="filters.date_to" (change)="load()" title="Date de fin" />
        <button class="btn btn-primary" (click)="load()">Filtrer</button>
        <button class="btn btn-ghost" (click)="reset()">🔄 Réinitialiser</button>
      </div>

      <app-skeleton-loader *ngIf="loading()" variant="table" [count]="10"></app-skeleton-loader>

      <div class="table-wrapper" *ngIf="!loading()">
        <table class="data-table">
          <thead>
            <tr>
              <th>Date</th>
              <th>Utilisateur</th>
              <th>Rôle</th>
              <th>Action</th>
              <th>Table</th>
              <th class="hide-mobile">Description</th>
            </tr>
          </thead>
          <tbody>
            <tr *ngFor="let log of logs()">
              <td>{{ log.created_at | date:'dd/MM/yy HH:mm' }}</td>
              <td>{{ log.user_email ?? log.user_id }}</td>
              <td>
                <span class="badge badge--gray">{{ log.user_role ?? '—' }}</span>
              </td>
              <td><code>{{ log.action }}</code></td>
              <td>{{ log.table_name ?? '—' }}</td>
              <td class="hide-mobile">{{ log.description ?? '—' }}</td>
            </tr>
          </tbody>
        </table>

        <div *ngIf="logs().length === 0" class="empty-msg">Aucun log trouvé pour ces critères.</div>

        <!-- Pagination -->
        <div class="pagination" *ngIf="totalPages() > 1">
          <button class="btn-page" [disabled]="page() === 1" (click)="changePage(page()-1)">◀</button>
          <button *ngFor="let p of pages()" class="btn-page" [class.active]="p === page()" (click)="changePage(p)">{{ p }}</button>
          <button class="btn-page" [disabled]="page() === totalPages()" (click)="changePage(page()+1)">▶</button>
        </div>
      </div>

    </main>
    <app-footer></app-footer>
  `,
  styleUrls: ['../users/users-list.component.scss']
})
export class AuditLogsComponent implements OnInit {
  private api   = inject(ApiService);
  private toast = inject(ToastService);

  // Modèle étendu car le backend retourne user_email, user_role en plus des champs de base
  logs    = signal<(AuditLog & { user_email?: string; user_role?: string })[]>([]);
  total   = signal(0);
  loading = signal(true);
  page    = signal(1);
  private readonly perPage = 50;

  // NOTE: le paramètre côté backend est "table_name" (pas "table")
  filters = { action: '', table_name: '', date_from: '', date_to: '' };

  totalPages() { return Math.max(1, Math.ceil(this.total() / this.perPage)); }
  pages()      { return Array.from({ length: this.totalPages() }, (_, i) => i + 1); }
  changePage(p: number) { this.page.set(p); this.load(); }

  ngOnInit() { this.load(); }

  load() {
    this.loading.set(true);

    // Construction des paramètres — on n'envoie que les filtres non vides
    const params: Record<string, string | number | boolean> = {
      page:  this.page(),
      limit: this.perPage,
    };
    if (this.filters.action)     params['action']     = this.filters.action.toUpperCase();
    if (this.filters.table_name) params['table_name'] = this.filters.table_name;
    if (this.filters.date_from)  params['date_from']  = this.filters.date_from;
    if (this.filters.date_to)    params['date_to']    = this.filters.date_to;

    this.api.get<any>('/logs/audit', params).subscribe({
      next: res => {
        if (res.success) {
          // ✅ FIX : le backend retourne { logs: [...], total, page, pages }
          // L'ancien code faisait res.data qui était undefined (res.data était l'objet entier)
          const data = res.data as any;
          this.logs.set(data.logs   ?? []);
          this.total.set(data.total ?? 0);
        }
        this.loading.set(false);
      },
      error: () => {
        this.loading.set(false);
        this.toast.error('Erreur de chargement du journal d\'audit');
      }
    });
  }

  reset() {
    this.filters = { action: '', table_name: '', date_from: '', date_to: '' };
    this.page.set(1);
    this.load();
  }
}
