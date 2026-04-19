// ── audit-log.model.ts ────────────────────────────────────────────────────
// Modèles TypeScript stricts pour le journal d'audit PharmaGeo CM
// Synchronisé avec backend FastAPI GET /api/v1/logs/audit

/** Catégories d'action pour la colorisation des badges */
export type AuditActionCategory =
  | 'CREATE'
  | 'UPDATE'
  | 'DELETE'
  | 'LOGIN'
  | 'LOGOUT'
  | 'AUTH_FAIL'
  | 'EXPORT'
  | 'ARCHIVE'
  | 'SECURITY'
  | 'OTHER';

/** Entrée brute retournée par le backend */
export interface AuditLogEntry {
  id:           string;
  user_id:      string;
  user_email:   string;
  user_name:    string;
  user_role:    string;
  action:       string;               // ex: "UPDATE_DOSAGE", "DELETE_RECORD"
  module:       string;               // ex: "Prescription", "Inventaire"
  table_name:   string;               // ex: "prescriptions", "inventory"
  description:  string | null;
  ip_address:   string | null;
  user_agent:   string | null;
  created_at:   string;               // ISO 8601
  // Détail diff
  old_value:    Record<string, unknown> | null;
  new_value:    Record<string, unknown> | null;
  // Sécurité
  transaction_id:    string | null;   // ex: "#TRX-94821-XP"
  event_source:      string | null;   // ex: "Clinical_API_v3"
  auth_method:       string | null;   // ex: "Bearer Token"
  signature_verified: boolean | null;
  integrity_hash:    string | null;   // SHA256
}

/** Réponse paginée du backend */
export interface AuditLogResponse {
  logs:  AuditLogEntry[];
  total: number;
  page:  number;
  pages: number;
}

/** Filtres actifs (forme interne du composant) */
export interface AuditFilters {
  user:   string;
  action: string;
  module: string;
  from:   string;
  to:     string;
}

/** Colonne de tri */
export interface SortState {
  column:    keyof AuditLogEntry | '';
  direction: 'asc' | 'desc';
}

// ── Helpers ───────────────────────────────────────────────────────────────

/** Retourne la catégorie sémantique d'une action */
export function getActionCategory(action: string): AuditActionCategory {
  const a = action.toUpperCase();
  if (a.startsWith('CREATE') || a === 'INSERT') return 'CREATE';
  if (a.startsWith('UPDATE') || a.startsWith('MODIFY') || a.startsWith('EDIT'))
    return 'UPDATE';
  if (a.startsWith('DELETE') || a.startsWith('REMOVE') || a.startsWith('PURGE'))
    return 'DELETE';
  if (a === 'LOGIN' || a === 'SIGNIN') return 'LOGIN';
  if (a === 'LOGOUT' || a === 'SIGNOUT') return 'LOGOUT';
  if (a === 'AUTH_FAIL' || a === 'ACCESS_DENIED' || a === 'UNAUTHORIZED')
    return 'AUTH_FAIL';
  if (a.startsWith('EXPORT') || a.startsWith('DOWNLOAD')) return 'EXPORT';
  if (a.startsWith('ARCHIVE')) return 'ARCHIVE';
  if (a.includes('SECURITY') || a.includes('BREACH')) return 'SECURITY';
  return 'OTHER';
}

/** Initiales depuis un nom complet */
export function getInitials(name: string): string {
  return name
    .split(' ')
    .map(p => p[0] ?? '')
    .slice(0, 2)
    .join('')
    .toUpperCase();
}

/** Tronque une adresse IP pour l'affichage (masque la fin) */
export function maskIp(ip: string | null): string {
  if (!ip) return '—';
  const parts = ip.split('.');
  if (parts.length === 4) return `${parts[0]}.${parts[1]}.*.*`;
  return ip.slice(0, 12) + '…';
}
