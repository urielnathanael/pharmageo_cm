// Nathanael Ketsiam — PharmaGeo CM — user.model.ts

export type UserRole = 'super_admin' | 'admin' | 'pharmacien' | 'patient';
export type UserStatus = 'active' | 'inactive' | 'blacklisted' | 'locked';

export interface User {
  id: number;
  first_name: string;
  last_name: string;
  email: string;
  phone?: string;
  role: UserRole;
  is_active: boolean;
  is_verified: boolean;
  is_blacklisted: boolean;
  blacklist_reason?: string;
  locked_until?: string;
  last_login_at?: string;
  login_count: number;
  created_at: string;
  updated_at?: string;
  avatar_url?: string;
}

export interface ConnectionLog {
  id: number;
  user_id?: number;        // Optionnel : absent pour les tentatives anonymes
  event_type?:
    | 'login_success'
    | 'login_failed'
    | 'logout'
    | 'token_refresh'
    | 'password_reset_request'
    | 'password_reset_success'
    | 'account_locked'
    | 'account_unlocked';
  ip_address?: string;     // Optionnel : peut être masqué selon config privacy
  user_agent?: string;
  city?: string;
  failure_reason?: string;
  created_at: string;
}

export interface AuditLog {
  id: number;
  user_id: number;
  action: string;
  table_name?: string;     // Optionnel : certains logs système sans table cible
  record_id?: number;
  description?: string;    // Optionnel : peut être omis pour les logs système
  old_values?: Record<string, unknown>;
  new_values?: Record<string, unknown>;
  created_at: string;
}

export interface UserFilters {
  search?: string;
  role?: UserRole | '';
  status?: UserStatus | '';
  date_from?: string;
  date_to?: string;
  page?: number;
  per_page?: number;
}

// Format de réponse unifié retourné par tous les endpoints backend
export interface ApiResponse<T> {
  success: boolean;
  data: T;
  message: string;
  total?: number;
  page?: number;
  per_page?: number;
}
