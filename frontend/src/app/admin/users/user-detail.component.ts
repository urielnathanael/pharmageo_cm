// Nathanael Ketsiam — PharmaGeo CM — user-detail.component.ts
import { Component, OnInit, signal, inject } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { NgFor, NgIf, NgClass, DatePipe } from '@angular/common';
import { UserAdminService } from '../../core/services/user-admin.service';
import { PrintService } from '../../core/services/print.service';
import { ToastService } from '../../core/services/toast.service';
import { AuthService } from '../../core/services/auth.service';
import { User, ConnectionLog, AuditLog } from '../../core/models/user.model';
import { SkeletonLoaderComponent } from '../../shared/components/skeleton-loader/skeleton-loader.component';
import { HeaderComponent } from '../../layout/header/header.component';
import { FooterComponent } from '../../layout/footer/footer.component';

@Component({
  selector: 'app-user-detail',
  standalone: true,
  imports: [RouterLink, NgFor, NgIf, NgClass, DatePipe,
    SkeletonLoaderComponent, HeaderComponent, FooterComponent],
  templateUrl: './user-detail.component.html',
  styleUrls: ['./users-list.component.scss']
})
export class UserDetailComponent implements OnInit {
  private route = inject(ActivatedRoute);
  private userSvc = inject(UserAdminService);
  private printSvc = inject(PrintService);
  private toast = inject(ToastService);
  private auth = inject(AuthService);

  user = signal<User | null>(null);
  logs = signal<ConnectionLog[]>([]);
  auditLogs = signal<AuditLog[]>([]);
  loading = signal(true);
  activeTab = signal<'info' | 'logs' | 'audit'>('info');

  ngOnInit(): void {
    const id = +this.route.snapshot.params['id'];
    this.userSvc.getUserById(id).subscribe({
      next: res => {
        if (res.success) this.user.set(res.data);
        this.loading.set(false);
      },
      error: () => { this.loading.set(false); this.toast.error('Utilisateur introuvable'); }
    });
    this.userSvc.getUserConnectionLogs(id).subscribe(res => {
      if (res.success) this.logs.set((res.data as any)?.logs ?? res.data ?? []);
    });
    this.userSvc.getUserAuditLogs(id).subscribe(res => {
      if (res.success) this.auditLogs.set((res.data as any)?.logs ?? res.data ?? []);
    });
  }

  eventClass(type: string | undefined): string {
    if (!type) return 'badge--gray';
    if (type.includes('success') || type.includes('unlock')) return 'badge--green';
    if (type.includes('failed') || type.includes('locked')) return 'badge--red';
    if (type.includes('refresh')) return 'badge--blue';
    if (type.includes('reset')) return 'badge--purple';
    return 'badge--gray';
  }

  statusLabel(): string {
    const u = this.user();
    if (!u) return '';
    if (u.is_blacklisted) return '⚫ Liste noire';
    if (!u.is_active) return '🔴 Désactivé';
    return '🟢 Actif';
  }

  async printFiche(): Promise<void> {
    const u = this.user();
    if (!u) return;
    const admin = `${this.auth.currentUser()?.first_name} ${this.auth.currentUser()?.last_name}`;
    await this.printSvc.printUserDetail(u, this.logs(), admin);
  }
}
