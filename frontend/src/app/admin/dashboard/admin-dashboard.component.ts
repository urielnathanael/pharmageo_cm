// ============================================================================
// PharmaGeo CM — admin-dashboard.component.ts
// Nathanael Ketsiam — Tableau de bord admin avec KPI, graphiques et alertes
// ============================================================================

import { Component, OnInit, OnDestroy, signal, inject } from '@angular/core';
import { RouterLink } from '@angular/router';
import { CommonModule } from '@angular/common';
import { Subject, forkJoin, interval, of, Observable } from 'rxjs';
import { takeUntil, switchMap, tap, catchError, startWith } from 'rxjs/operators';
import { ApiService } from '../../core/services/api.service';
import { ToastService } from '../../core/services/toast.service';
import { KpiCardComponent } from './components/kpi-card/kpi-card.component';
import { BarChartWidgetComponent } from './components/bar-chart-widget/bar-chart-widget.component';
import { DonutChartWidgetComponent } from './components/donut-chart-widget/donut-chart-widget.component';
import { AlertsWidgetComponent } from './components/alerts-widget/alerts-widget.component';
import { ServerHealthWidgetComponent } from './components/server-health-widget/server-health-widget.component';

// ============================================================================
// INTERFACES & TYPES
// ============================================================================

interface KpiMetric {
  icon: string;
  value: number | string;
  label: string;
  color: 'cyan' | 'green' | 'red' | 'amber' | 'blue';
  suffix?: string;
  link?: string;
}

interface BarChartData {
  labels: string[];
  values: number[];
}

interface DonutChartItem {
  label: string;
  value: number;
  percentage: number;
}

interface CriticalAlert {
  id: string;
  type: 'sync' | 'security' | 'database';
  title: string;
  description: string;
  timestamp: string;
  severity: 'critical';
}

interface ServerHealth {
  cpu_usage: number;
  ram_usage: number;
  disk_usage: number;
  uptime_percentage: number;
}

interface DashboardData {
  kpi: {
    global_rea: number;
    sku_total: number;
    accounts_total: number;
    stability_uptime: number;
  };
  reservations_trend: BarChartData;
  network_distribution: DonutChartItem[];
  critical_alerts: CriticalAlert[];
  server_health: ServerHealth;
}

interface WidgetState<T> {
  loading: boolean;
  error: string | null;
  data: T | null;
}

// ============================================================================
// COMPONENT
// ============================================================================

@Component({
  selector: 'app-admin-dashboard',
  standalone: true,
  imports: [
    CommonModule,
    RouterLink,
    KpiCardComponent,
    BarChartWidgetComponent,
    DonutChartWidgetComponent,
    AlertsWidgetComponent,
    ServerHealthWidgetComponent
  ],
  templateUrl: './admin-dashboard.component.html',
  styleUrls: ['./admin-dashboard.component.scss']
})
export class AdminDashboardComponent implements OnInit, OnDestroy {
  private api = inject(ApiService);
  private toast = inject(ToastService);
  private destroy$ = new Subject<void>();

  // ========================================================================
  // SIGNALS — État global & widgets
  // ========================================================================

  // Widget KPI (4 cartes)
  kpiWidget = signal<WidgetState<KpiMetric[]>>({
    loading: true,
    error: null,
    data: null
  });

  // Graphique : Volume de réservations (7 jours)
  reservationsWidget = signal<WidgetState<BarChartData>>({
    loading: true,
    error: null,
    data: null
  });

  // Graphique : Répartition réseau (donut)
  networkWidget = signal<WidgetState<DonutChartItem[]>>({
    loading: true,
    error: null,
    data: null
  });

  // Widget : Alertes critiques
  alertsWidget = signal<WidgetState<CriticalAlert[]>>({
    loading: true,
    error: null,
    data: null
  });

  // Widget : Santé serveurs
  healthWidget = signal<WidgetState<ServerHealth>>({
    loading: true,
    error: null,
    data: null
  });

  // Metadata
  lastSync = signal<Date>(new Date());
  syncInterval = signal<number>(30); // secondes

  // ========================================================================
  // LIFECYCLE
  // ========================================================================

  ngOnInit(): void {
    this.loadAllWidgets();
    this.setupAutoRefresh();
  }

  ngOnDestroy(): void {
    this.destroy$.next();
    this.destroy$.complete();
  }

  // ========================================================================
  // CHARGEMENT DONNÉES
  // ========================================================================

  /**
   * Charge tous les widgets en parallèle
   * Gestion erreur partielle : un widget échoue ≠ crash global
   * Retourne un Observable pour être utilisé dans switchMap
   */
  private loadAllWidgets(): Observable<any> {
    return forkJoin({
      kpi: this.loadKpiMetrics(),
      reservations: this.loadReservationsTrend(),
      network: this.loadNetworkDistribution(),
      alerts: this.loadCriticalAlerts(),
      health: this.loadServerHealth()
    }).pipe(
      tap(() => this.lastSync.set(new Date())),
      catchError(err => {
        console.error('[AdminDashboard] Erreur lors du chargement', err);
        this.toast.error('Erreur lors du chargement du tableau de bord');
        return of(null);
      })
    );
  }

  /**
   * Refresh auto toutes les N secondes
   */
  private setupAutoRefresh(): void {
    interval(this.syncInterval() * 1000)
      .pipe(
        startWith(0),
        switchMap(() => this.loadAllWidgets()),
        takeUntil(this.destroy$)
      )
      .subscribe();
  }

  /**
   * Charge les 4 KPI : Pharmacies, Médicaments, Utilisateurs, Uptime
   */
  private loadKpiMetrics() {
    return this.api.get<any>('/admin/stats')
      .pipe(
        tap(res => {
          if (res.success && res.data) {
            const kpiMetrics: KpiMetric[] = [
              {
                icon: '💊',
                value: res.data.total_pharmacies || 0,
                label: 'Pharmacies Actives',
                color: 'cyan',
                link: '/admin/pharmacies'
              },
              {
                icon: '🩹',
                value: res.data.total_medicines || 0,
                label: 'Médicaments Répertoriés',
                color: 'cyan',
                link: '/admin/medicines'
              },
              {
                icon: '👥',
                value: res.data.total_users || 0,
                label: 'Utilisateurs Vault',
                color: 'cyan',
                link: '/admin/users'
              },
              {
                icon: '⚡',
                value: res.data.uptime_percentage || 0,
                label: 'Uptime Système',
                color: 'cyan',
                suffix: '%',
                link: '/admin/server-health'
              }
            ];
            this.kpiWidget.set({ loading: false, error: null, data: kpiMetrics });
          }
        }),
        catchError(err => {
          console.error('[KPI] Erreur', err);
          this.kpiWidget.set({
            loading: false,
            error: 'Impossible de charger les KPI',
            data: null
          });
          return of(null);
        })
      );
  }

  /**
   * Charge les données de tendance : Volume de réservations (7 jours)
   */
  private loadReservationsTrend() {
    return this.api.get<any>('/admin/stats/reservations-trend')
      .pipe(
        tap(res => {
          if (res.success && res.data) {
            const chartData: BarChartData = {
              labels: res.data.labels || ['LUN', 'MAR', 'MER', 'JEU', 'VEN', 'SAM', 'DIM'],
              values: res.data.values || [120, 150, 100, 200, 180, 220, 280]
            };
            this.reservationsWidget.set({ loading: false, error: null, data: chartData });
          }
        }),
        catchError(err => {
          console.error('[Reservations] Erreur', err);
          this.reservationsWidget.set({
            loading: false,
            error: 'Impossible de charger les réservations',
            data: null
          });
          return of(null);
        })
      );
  }

  /**
   * Charge la répartition réseau : Donut chart
   */
  private loadNetworkDistribution() {
    return this.api.get<any>('/admin/stats/network-distribution')
      .pipe(
        tap(res => {
          if (res.success && res.data) {
            const networkData: DonutChartItem[] = res.data.items || [
              { label: 'Standard Cloud', value: 100, percentage: 70 },
              { label: 'Direct Vault API', value: 28, percentage: 20 },
              { label: 'On-Premise Hub', value: 15, percentage: 10 }
            ];
            this.networkWidget.set({ loading: false, error: null, data: networkData });
          }
        }),
        catchError(err => {
          console.error('[Network] Erreur', err);
          this.networkWidget.set({
            loading: false,
            error: 'Impossible de charger la répartition réseau',
            data: null
          });
          return of(null);
        })
      );
  }

  /**
   * Charge les alertes critiques (dernières 3)
   */
  private loadCriticalAlerts() {
    return this.api.get<any>('/admin/alerts/critical')
      .pipe(
        tap(res => {
          if (res.success && res.data) {
            const alerts: CriticalAlert[] = res.data.alerts || [];
            this.alertsWidget.set({ loading: false, error: null, data: alerts });
          }
        }),
        catchError(err => {
          console.error('[Alerts] Erreur', err);
          this.alertsWidget.set({
            loading: false,
            error: 'Impossible de charger les alertes',
            data: null
          });
          return of(null);
        })
      );
  }

  /**
   * Charge la santé serveurs : CPU, RAM, Disk, Uptime
   */
  private loadServerHealth() {
    return this.api.get<any>('/admin/server-health')
      .pipe(
        tap(res => {
          if (res.success && res.data) {
            const health: ServerHealth = {
              cpu_usage: res.data.cpu_usage || 0,
              ram_usage: res.data.ram_usage || 0,
              disk_usage: res.data.disk_usage || 0,
              uptime_percentage: res.data.uptime_percentage || 99.9
            };
            this.healthWidget.set({ loading: false, error: null, data: health });
          }
        }),
        catchError(err => {
          console.error('[Health] Erreur', err);
          this.healthWidget.set({
            loading: false,
            error: 'Impossible de charger la santé serveurs',
            data: null
          });
          return of(null);
        })
      );
  }

  // ========================================================================
  // ACTIONS
  // ========================================================================

  /**
   * Refresh manuel — Recharge tous les widgets
   */
  onRefresh(): void {
    this.kpiWidget.set({ ...this.kpiWidget(), loading: true });
    this.reservationsWidget.set({ ...this.reservationsWidget(), loading: true });
    this.networkWidget.set({ ...this.networkWidget(), loading: true });
    this.alertsWidget.set({ ...this.alertsWidget(), loading: true });
    this.healthWidget.set({ ...this.healthWidget(), loading: true });

    this.loadAllWidgets().subscribe();
    this.toast.success('Tableau de bord actualisé');
  }

  /**
   * Export CSV — Exporte les données KPI
   */
  onExportCsv(): void {
    const kpi = this.kpiWidget().data;
    if (!kpi) {
      this.toast.warning('Aucune donnée à exporter');
      return;
    }

    const csvContent = [
      ['Métrique', 'Valeur'],
      ...kpi.map(k => [k.label, k.value])
    ]
      .map(row => row.join(','))
      .join('\n');

    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = `pharmageo-kpi-${new Date().toISOString().split('T')[0]}.csv`;
    link.click();

    this.toast.success('Fichier CSV téléchargé');
  }

  /**
   * Format : temps écoulé depuis la dernière synchro
   */
  getTimeSinceSyncText(): string {
    const now = new Date();
    const lastSync = this.lastSync();
    const diffSeconds = Math.floor((now.getTime() - lastSync.getTime()) / 1000);

    if (diffSeconds < 60) return 'À l\'instant';
    if (diffSeconds < 3600) return `Il y a ${Math.floor(diffSeconds / 60)}m`;
    return `Il y a ${Math.floor(diffSeconds / 3600)}h`;
  }
}
