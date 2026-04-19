// Nathanael Ketsiam — PharmaGeo CM — user-admin.service.ts
// FIX v5.1 : mapping des paramètres frontend → backend
//   • per_page  → limit  (backend attend "limit", pas "per_page")
//   • status    → is_active / is_blacklisted  (backend attend des booléens)
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { ApiService } from './api.service';
import { User, UserFilters, ApiResponse } from '../models/user.model';

interface UsersPage { users: User[]; total: number; page: number; pages: number; }

/** Convertit les filtres frontend vers les paramètres attendus par le backend */
function toBackendParams(filters: UserFilters): Record<string, string | number | boolean> {
  const params: Record<string, string | number | boolean> = {};

  if (filters.search)    params['search'] = filters.search;
  if (filters.role)      params['role']   = filters.role;
  if (filters.page)      params['page']   = filters.page;
  if (filters.date_from) params['date_from'] = filters.date_from;
  if (filters.date_to)   params['date_to']   = filters.date_to;

  // per_page → limit (le backend n'accepte que "limit")
  const perPage = filters.per_page ?? 20;
  params['limit'] = perPage;

  // status (string) → is_active / is_blacklisted (booléens)
  // Backend: is_active=false affiche désactivés, is_blacklisted=true affiche liste noire
  switch (filters.status) {
    case 'active':
      params['is_active']      = true;
      params['is_blacklisted'] = false;
      break;
    case 'inactive':
      params['is_active']      = false;
      params['is_blacklisted'] = false;
      break;
    case 'blacklisted':
      params['is_blacklisted'] = true;
      break;
    case 'locked':
      // "locked" n'est pas un champ backend direct — on filtre côté frontend
      // On renvoie tous les inactifs ; le composant peut filtrer sur login_attempts
      params['is_active'] = false;
      break;
    // case '': pas de filtre → on n'ajoute rien
  }

  return params;
}

@Injectable({ providedIn: 'root' })
export class UserAdminService {
  constructor(private api: ApiService) {}

  getUsers(filters: UserFilters = {}): Observable<ApiResponse<UsersPage>> {
    return this.api.get<UsersPage>('/users', toBackendParams(filters));
  }

  getUserById(id: number): Observable<ApiResponse<User>> {
    return this.api.get<User>(`/users/${id}`);
  }

  createUser(data: {
    email: string; password: string;
    first_name: string; last_name: string;
    phone?: string; role: string;
  }): Observable<ApiResponse<User>> {
    return this.api.post<User>('/users', data);
  }

  updateUser(id: number, data: {
    first_name?: string; last_name?: string;
    phone?: string; avatar_url?: string;
  }): Observable<ApiResponse<User>> {
    return this.api.put<User>(`/users/${id}`, data);
  }

  activateUser(id: number): Observable<ApiResponse<{ message: string; user: User }>> {
    return this.api.post(`/users/${id}/activate`, {});
  }

  deactivateUser(id: number, reason: string): Observable<ApiResponse<{ message: string; user: User }>> {
    return this.api.post(`/users/${id}/deactivate`, { reason });
  }

  blacklistUser(id: number, reason: string): Observable<ApiResponse<{ message: string; user: User }>> {
    return this.api.post(`/users/${id}/blacklist`, { reason });
  }

  unblacklistUser(id: number): Observable<ApiResponse<{ message: string; user: User }>> {
    return this.api.post(`/users/${id}/unblacklist`, {});
  }

  resetPasswordAdmin(id: number): Observable<ApiResponse<{ message: string }>> {
    return this.api.post(`/users/${id}/reset-password-admin`, {});
  }

  getUserHistory(id: number, page = 1, limit = 20): Observable<ApiResponse<{ history: any[]; total: number }>> {
    return this.api.get(`/users/${id}/history`, { page, limit });
  }

  searchUsers(filters: UserFilters): Observable<ApiResponse<UsersPage>> {
    return this.api.get<UsersPage>('/users/search', toBackendParams(filters));
  }

  getUserConnectionLogs(id: number, page = 1): Observable<ApiResponse<any>> {
    return this.api.get('/logs/connections', { user_id: id, page, limit: 20 });
  }

  getUserAuditLogs(id: number, page = 1): Observable<ApiResponse<any>> {
    return this.api.get('/logs/audit', { user_id: id, page, limit: 20 });
  }
}
