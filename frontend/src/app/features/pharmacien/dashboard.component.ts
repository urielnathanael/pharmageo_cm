// Nathanael Ketsiam — PharmaGeo CM — pharmacien dashboard.component.ts
import { Component, OnInit, signal, inject } from '@angular/core';
import { RouterLink } from '@angular/router';
import { NgFor, NgIf, NgClass, DatePipe } from '@angular/common';
import { ApiService } from '../../core/services/api.service';
import { AuthService } from '../../core/services/auth.service';
import { HeaderComponent } from '../../layout/header/header.component';
import { FooterComponent } from '../../layout/footer/footer.component';
import { SkeletonLoaderComponent } from '../../shared/components/skeleton-loader/skeleton-loader.component';

interface PharmacienStats {
  total_stocks: number;
  out_of_stock: number;
  unread_alerts: number;
  last_update: string | null;
  is_verified: boolean;
  top_searched: { name: string; count: number }[];
}

@Component({
  selector: 'app-pharmacien-dashboard',
  standalone: true,
  imports: [RouterLink, NgFor, NgIf, NgClass, DatePipe, SkeletonLoaderComponent, HeaderComponent, FooterComponent],
  templateUrl: './dashboard.component.html',
  styleUrls: ['./dashboard.component.scss']
})
export class PharmacienDashboardComponent implements OnInit {
  private api = inject(ApiService);
  auth = inject(AuthService);
  stats = signal<PharmacienStats | null>(null);
  loading = signal(true);

  get user() { return this.auth.currentUser(); }

  ngOnInit(): void {
    this.api.get<PharmacienStats>('/pharmacien/dashboard/stats').subscribe({
      next: res => { if (res.success) this.stats.set(res.data); this.loading.set(false); },
      error: () => {
        this.stats.set({ total_stocks: 0, out_of_stock: 0, unread_alerts: 0, last_update: null, is_verified: false, top_searched: [] });
        this.loading.set(false);
      }
    });
  }
}
