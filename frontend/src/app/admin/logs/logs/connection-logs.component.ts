// Nathanael Ketsiam — PharmaGeo CM — connection-logs.component.ts
// FIX v5.1 :
//   • 2 appels distincts : GET /logs/connections  +  GET /logs/connections/stats
//   • Mapping data shape : {logs, total, page} — plus de .stats inexistant
//   • Filtre email remplacé par ip_address (seul filtre supporté par le backend)
//   • location_city → city dans le template (champ retourné par le backend)
import { Component, OnInit, signal, inject } from '@angular/core';
import { NgFor, NgIf, NgClass, DatePipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { forkJoin } from 'rxjs';
import { ApiService } from '../../core/services/api.service';
import { PrintService } from '../../core/services/print.service';
import { ToastService } from '../../core/services/toast.service';
import { AuthService } from '../../core/services/auth.service';
import { ConnectionLog } from '../../core/models/user.model';
import { SkeletonLoaderComponent } from '../../shared/components/skeleton-loader/skeleton-loader.component';
import { HeaderComponent } from '../../layout/header/header.component';
import { FooterComponent } from '../../layout/footer/footer.component';

interface LogStats {
  success_today: number;
  failed_today: number;
  locked_accounts: number;
  active_users_7d: number;
}

@Component({
  selector: 'app-connection-logs',
  standalone: true,
  imports: [NgFor, NgIf, NgClass, DatePipe, FormsModule,
    SkeletonLoaderComponent, HeaderComponent, FooterComponent],
  templateUrl: './connection-logs.component.html',
  styleUrls: ['./connection-logs.component.scss']
})
export class ConnectionLogsComponent implements OnInit {
  private api       = inject(ApiService);
  private printSvc  = inject(PrintService);
  private toast     = inject(ToastService);
  private auth      = inject(AuthService);

  logs    = signal<ConnectionLog[]>([]);
  stats   = signal<LogStats>({ success_today: 0, failed_today: 0, locked_accounts: 0, active_users_7d: 0 });
  loading = signal(true);
  today   = new Date().toLocaleDateString('fr-FR');

  // NOTE: "email" est retiré — le backend filtre par ip_address, event_type, date_from, date_to
  // Si le besoin de filtre par email revient, il faudra ajouter un champ "user_email" côté backend
  filters = { event_type: '', date_from: '', date_to: '', ip_address: '' };

  ngOnInit(): void { this.load(); }

  load(): void {
    this.loading.set(true);

    // Construction des paramètres — on n'envoie que les filtres non vides
    const params: Record<string, string | number | boolean> = {};
    if (this.filters.event_type)  params['event_type']  = this.filters.event_type;
    if (this.filters.date_from)   params['date_from']   = this.filters.date_from;
    if (this.filters.date_to)     params['date_to']     = this.filters.date_to;
    if (this.filters.ip_address)  params['ip_address']  = this.filters.ip_address;

    // Deux appels parallèles : logs + stats (endpoints séparés)
    forkJoin({
      logs:  this.api.get<{ logs: any[]; total: number; page: number; pages: number }>('/logs/connections', params),
      stats: this.api.get<any>('/logs/connections/stats')
    }).subscribe({
      next: ({ logs: logsRes, stats: statsRes }) => {
        // --- Logs : le backend retourne { logs: [...], total, page, pages }
        if (logsRes.success) {
          const raw = (logsRes.data as any).logs ?? [];
          // Normalisation : location_city → city (le backend retourne location_city)
          this.logs.set(raw.map((l: any) => ({
            ...l,
            city: l.city ?? l.location_city ?? null
          })));
        }

        // --- Stats : le backend retourne { totals: { success, failed, locked }, daily_activity, ... }
        if (statsRes.success) {
          const t = (statsRes.data as any).totals ?? {};
          // Le backend retourne des totaux sur 30j — on les utilise comme approximation
          // "active_users_7d" n'existe pas côté backend ; on calcule depuis daily_activity
          const daily: any[] = (statsRes.data as any).daily_activity ?? [];
          const sevenDaysAgo = new Date();
          sevenDaysAgo.setDate(sevenDaysAgo.getDate() - 7);
          const activeRecent = daily
            .filter(d => new Date(d.day) >= sevenDaysAgo)
            .reduce((sum: number, d: any) => sum + (d.success ?? 0), 0);

          this.stats.set({
            success_today:  t.success    ?? 0,
            failed_today:   t.failed     ?? 0,
            locked_accounts: t.locked    ?? 0,
            active_users_7d: activeRecent
          });
        }

        this.loading.set(false);
      },
      error: () => {
        this.loading.set(false);
        this.toast.error('Erreur de chargement des logs');
      }
    });
  }

  resetFilters(): void {
    this.filters = { event_type: '', date_from: '', date_to: '', ip_address: '' };
    this.load();
  }

  eventClass(type: string | undefined): string {
    if (!type) return 'badge--gray';
    if (type.includes('success') || type.includes('unlock')) return 'badge--green';
    if (type.includes('failed')  || type.includes('locked')) return 'badge--red';
    if (type.includes('logout'))   return 'badge--gray';
    if (type.includes('refresh'))  return 'badge--blue';
    if (type.includes('reset'))    return 'badge--purple';
    return 'badge--gray';
  }

  async exportPdf(): Promise<void> {
    const admin = `${this.auth.currentUser()?.first_name} ${this.auth.currentUser()?.last_name}`;
    await this.printSvc.printConnectionLogs(this.logs(), admin);
  }

  exportCsv(): void {
    this.printSvc.exportToCsv(
      this.logs() as unknown as Record<string, unknown>[],
      ['created_at', 'user_id', 'event_type', 'ip_address', 'failure_reason'],
      'pharmageo-connexions'
    );
  }
}
