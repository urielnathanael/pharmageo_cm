// Nathanael Ketsiam — PharmaGeo CM — patient-dashboard.component.ts
import { Component, OnInit, signal, inject } from '@angular/core';
import { RouterLink } from '@angular/router';
import { NgFor, NgIf } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { SearchService } from '../../core/services/search.service';
import { AuthService } from '../../core/services/auth.service';
import { HeaderComponent } from '../../layout/header/header.component';
import { FooterComponent } from '../../layout/footer/footer.component';

@Component({
  selector: 'app-patient-dashboard',
  standalone: true,
  imports: [RouterLink, NgFor, NgIf, FormsModule, HeaderComponent, FooterComponent],
  template: `
    <app-header></app-header>
    <main class="dash">
      <div class="dash__welcome">
        <h1>Bonjour, {{ user?.first_name }} 👋</h1>
        <p>Trouvez vos médicaments dans les pharmacies proches de vous.</p>
      </div>

      <!-- Recherche rapide -->
      <div class="quick-search">
        <input class="quick-search__input" type="text"
               placeholder="💊 Rechercher un médicament..."
               [(ngModel)]="query"
               (keyup.enter)="goSearch()" />
        <button class="quick-search__btn" (click)="goSearch()">Rechercher</button>
      </div>

      <!-- Recherches récentes -->
      <section *ngIf="recentSearches().length > 0" class="recent-section">
        <h2>🕐 Dernières recherches</h2>
        <div class="recent-list">
          <a *ngFor="let s of recentSearches()" class="recent-chip"
             [routerLink]="['/search']" [queryParams]="{q: s.query}">
            {{ s.query }}
          </a>
        </div>
      </section>

      <div class="disclaimer-box">
        ⚕️ PharmaGeo CM est un outil de localisation. Consultez toujours un professionnel de santé.
      </div>
    </main>
    <app-footer></app-footer>
  `,
  styles: [`
    .dash { max-width: 800px; margin: 0 auto; padding: 2rem 1rem; }
    .dash__welcome h1 { font-size: 1.5rem; font-weight: 700; margin: 0; }
    .dash__welcome p { color: #6b7280; margin: 0.5rem 0 1.5rem; }
    .quick-search { display: flex; gap: 0.5rem; margin-bottom: 2rem;
      .quick-search__input { flex: 1; height: 56px; padding: 0 1rem; border: 2px solid #d1d5db; border-radius: 10px; font-size: 1rem; outline: none;
        &:focus { border-color: #2563eb; } }
      .quick-search__btn { min-height: 56px; padding: 0 1.5rem; background: #2563eb; color: #fff; border: none; border-radius: 10px; font-size: 1rem; font-weight: 600; cursor: pointer; } }
    .recent-section h2 { font-size: 1rem; font-weight: 600; margin: 0 0 0.75rem; }
    .recent-list { display: flex; flex-wrap: wrap; gap: 0.5rem; margin-bottom: 1.5rem; }
    .recent-chip { background: #eff6ff; color: #2563eb; padding: 0.5rem 1rem; border-radius: 9999px; font-size: 0.9rem; text-decoration: none; min-height: 40px; display: flex; align-items: center;
      &:hover { background: #dbeafe; } }
    .disclaimer-box { background: #fef3c7; border: 1px solid #fcd34d; border-radius: 8px; padding: 1rem; font-size: 0.9rem; color: #92400e; }
  `]
})
export class PatientDashboardComponent implements OnInit {
  private searchSvc = inject(SearchService);
  private auth = inject(AuthService);
  private router = inject(Router);

  query = '';
  recentSearches = signal<{ query: string; timestamp: number }[]>([]);
  get user() { return this.auth.currentUser(); }

  ngOnInit(): void {
    this.recentSearches.set(this.searchSvc.getRecentSearches().slice(0, 5));
  }

  goSearch(): void {
    if (this.query.trim()) {
      this.router.navigate(['/search'], { queryParams: { q: this.query.trim() } });
    }
  }
}
