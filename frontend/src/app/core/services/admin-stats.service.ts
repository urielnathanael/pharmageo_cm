// ============================================================================
// PharmaGeo CM — admin-stats.service.ts
// Service pour récupérer les données du dashboard admin
// ============================================================================

import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { ApiService } from '../../core/services/api.service';

// ============================================================================
// INTERFACES
// ============================================================================

export interface AdminStatsResponse {
  total_pharmacies: number;
  total_medicines: number;
  total_users: number;
  uptime_percentage: number;
}

export interface ReservationsTrendResponse {
  labels: string[];
  values: number[];
}

export interface NetworkDistributionItem {
  label: string;
  value: number;
  percentage: number;
}

export interface NetworkDistributionResponse {
  items: NetworkDistributionItem[];
}

export interface CriticalAlertItem {
  id: string;
  type: 'sync' | 'security' | 'database';
  title: string;
  description: string;
  timestamp: string;
  severity: 'critical';
}

export interface CriticalAlertsResponse {
  alerts: CriticalAlertItem[];
}

export interface ServerHealthResponse {
  cpu_usage: number;
  ram_usage: number;
  disk_usage: number;
  uptime_percentage: number;
}

// ============================================================================
// SERVICE
// ============================================================================

@Injectable({
  providedIn: 'root'
})
export class AdminStatsService {
  private api = inject(ApiService);

  /**
   * Récupère les 4 KPI principaux
   * GET /api/v1/admin/stats
   */
  getStats(): Observable<any> {
    return this.api.get<AdminStatsResponse>('/admin/stats');
  }

  /**
   * Récupère la tendance des réservations (7 derniers jours)
   * GET /api/v1/admin/stats/reservations-trend
   */
  getReservationsTrend(): Observable<any> {
    return this.api.get<ReservationsTrendResponse>('/admin/stats/reservations-trend');
  }

  /**
   * Récupère la répartition réseau
   * GET /api/v1/admin/stats/network-distribution
   */
  getNetworkDistribution(): Observable<any> {
    return this.api.get<NetworkDistributionResponse>('/admin/stats/network-distribution');
  }

  /**
   * Récupère les alertes critiques (dernières 3)
   * GET /api/v1/admin/alerts/critical
   */
  getCriticalAlerts(): Observable<any> {
    return this.api.get<CriticalAlertsResponse>('/admin/alerts/critical');
  }

  /**
   * Récupère la santé des serveurs
   * GET /api/v1/admin/server-health
   */
  getServerHealth(): Observable<any> {
    return this.api.get<ServerHealthResponse>('/admin/server-health');
  }
}
