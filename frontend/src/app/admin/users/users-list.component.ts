// Nathanael Ketsiam — PharmaGeo CM — users-list.component.ts
import { Component, OnInit, signal, inject } from '@angular/core';
import { RouterLink } from '@angular/router';
import { NgFor, NgIf, NgClass, DatePipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { debounceTime, Subject, switchMap, distinctUntilChanged } from 'rxjs';
import { UserAdminService } from '../../core/services/user-admin.service';
import { PrintService } from '../../core/services/print.service';
import { ToastService } from '../../core/services/toast.service';
import { AuthService } from '../../core/services/auth.service';
import { User, UserFilters } from '../../core/models/user.model';
import { SkeletonLoaderComponent } from '../../shared/components/skeleton-loader/skeleton-loader.component';
import { EmptyStateComponent } from '../../shared/components/empty-state/empty-state.component';
import { HeaderComponent } from '../../layout/header/header.component';
import { FooterComponent } from '../../layout/footer/footer.component';

@Component({
  selector: 'app-users-list',
  standalone: true,
  imports: [RouterLink, NgFor, NgIf, NgClass, DatePipe, FormsModule,
    SkeletonLoaderComponent, EmptyStateComponent, HeaderComponent, FooterComponent],
  templateUrl: './users-list.component.html',
  styleUrls: ['./users-list.component.scss']
})
export class UsersListComponent implements OnInit {
  private userSvc = inject(UserAdminService);
  private printSvc = inject(PrintService);
  private toast = inject(ToastService);
  private auth = inject(AuthService);

  users = signal<User[]>([]);
  total = signal(0);
  loading = signal(false);
  page = signal(1);
  perPage = 20;
  openMenuId = signal<number | null>(null);

  // Modal state
  showConfirmModal = signal(false);
  confirmAction = signal<'deactivate' | 'blacklist' | null>(null);
  confirmUserId = signal<number | null>(null);
  confirmReason = signal('');

  filters: UserFilters = { search: '', role: '', status: '', page: 1, per_page: 20 };
  private search$ = new Subject<string>();

  ngOnInit(): void {
    this.load();
    this.search$.pipe(
      debounceTime(300),
      distinctUntilChanged(),
      switchMap(q => {
        this.filters.search = q;
        this.filters.page = 1;
        this.loading.set(true);
        return this.userSvc.getUsers(this.filters);
      })
    ).subscribe(res => {
      if (res.success) { this.users.set((res.data as any).users ?? []); this.total.set((res.data as any).total ?? 0); }
      this.loading.set(false);
    });
  }

  load(): void {
    this.loading.set(true);
    this.userSvc.getUsers({ ...this.filters, page: this.page() }).subscribe({
      next: res => {
        if (res.success) { this.users.set((res.data as any).users ?? []); this.total.set((res.data as any).total ?? 0); }
        this.loading.set(false);
      },
      error: () => { this.loading.set(false); this.toast.error('Erreur de chargement des utilisateurs'); }
    });
  }

  onSearch(q: string) { this.search$.next(q); }
  applyFilters() { this.page.set(1); this.load(); }
  resetFilters() { this.filters = { search: '', role: '', status: '', page: 1, per_page: 20 }; this.load(); }
  changePage(p: number) { this.page.set(p); this.load(); }
  toggleMenu(id: number) { this.openMenuId.set(this.openMenuId() === id ? null : id); }
  get totalPages() { return Math.ceil(this.total() / this.perPage); }
  pages() { return Array.from({ length: this.totalPages }, (_, i) => i + 1); }

  statusLabel(u: User): string {
    if (u.is_blacklisted) return 'Liste noire';
    if (!u.is_active) return 'Désactivé';
    return 'Actif';
  }
  statusClass(u: User): string {
    if (u.is_blacklisted) return 'badge--black';
    if (!u.is_active) return 'badge--red';
    return 'badge--green';
  }
  roleClass(role: string): string {
    return { super_admin: 'badge--purple', admin: 'badge--red', pharmacien: 'badge--blue', patient: 'badge--gray' }[role] ?? '';
  }

  openConfirm(action: 'deactivate' | 'blacklist', userId: number): void {
    this.confirmAction.set(action);
    this.confirmUserId.set(userId);  // userId is now number
    this.confirmReason.set('');
    this.showConfirmModal.set(true);
    this.openMenuId.set(null);
  }

  submitConfirm(): void {
    const id = this.confirmUserId()!;
    const reason = this.confirmReason().trim();
    if (!reason) { this.toast.error('Le motif est obligatoire'); return; }
    const action = this.confirmAction() === 'deactivate'
      ? this.userSvc.deactivateUser(id, reason)
      : this.userSvc.blacklistUser(id, reason);

    action.subscribe({
      next: () => {
        this.toast.success('Action effectuée avec succès');
        this.showConfirmModal.set(false);
        this.load();
      },
      error: () => this.toast.error('Erreur lors de l\'opération')
    });
  }

  activate(id: number): void {
    this.userSvc.activateUser(id).subscribe({
      next: () => { this.toast.success('Utilisateur activé'); this.load(); },
      error: () => this.toast.error('Erreur lors de l\'activation')
    });
    this.openMenuId.set(null);
  }

  unblacklist(id: number): void {
    this.userSvc.unblacklistUser(id).subscribe({
      next: () => { this.toast.success('Utilisateur retiré de la liste noire'); this.load(); },
      error: () => this.toast.error('Erreur lors de l\'opération')
    });
    this.openMenuId.set(null);
  }

  resetPassword(id: number): void {
    this.userSvc.resetPasswordAdmin(id).subscribe({
      next: () => this.toast.success('Email de réinitialisation envoyé'),
      error: () => this.toast.error('Erreur lors de l\'envoi')
    });
    this.openMenuId.set(null);
  }

  async exportPdf(): Promise<void> {
    await this.printSvc.printUsersList(this.users(), this.auth.currentUser()?.first_name + ' ' + this.auth.currentUser()?.last_name);
  }

  exportCsv(): void {
    this.printSvc.exportToCsv(
      this.users() as unknown as Record<string, unknown>[],
      ['first_name', 'last_name', 'email', 'phone', 'role', 'is_active', 'created_at'],
      'pharmageo-utilisateurs'
    );
  }
}
