// Nathanael Ketsiam — PharmaGeo CM — app.routes.ts
import { Routes } from '@angular/router';
import { authGuard, roleGuard } from './core/guards/auth.guard';

export const routes: Routes = [
  // ─── PUBLIQUES ───────────────────────────────────────────────
  {
    path: '',
    loadComponent: () => import('./features/auth/landing.component').then(m => m.LandingComponent)
  },
  {
    path: 'login',
    loadComponent: () => import('./features/auth/login.component').then(m => m.LoginComponent)
  },
  {
    path: 'register',
    loadComponent: () => import('./features/auth/register.component').then(m => m.RegisterComponent)
  },
  {
    path: 'forgot-password',
    loadComponent: () => import('./features/auth/forgot-password.component').then(m => m.ForgotPasswordComponent)
  },
  {
    path: 'reset-password/:token',
    loadComponent: () => import('./features/auth/reset-password.component').then(m => m.ResetPasswordComponent)
  },
  {
    path: 'terms',
    loadComponent: () => import('./features/auth/terms.component').then(m => m.TermsComponent)
  },
  {
    path: 'privacy',
    loadComponent: () => import('./features/auth/privacy.component').then(m => m.PrivacyComponent)
  },
  {
    path: 'help/report',
    loadComponent: () => import('./features/auth/report-error.component').then(m => m.ReportErrorComponent)
  },
  {
    path: 'pharmacy-register',
    loadComponent: () => import('./features/auth/pharmacy-register.component').then(m => m.PharmacyRegisterComponent)
  },
  // ─── VÉRIFICATION EMAIL (TÂCHE C) ─────────────────────────────
  {
    path: 'verify-email',
    loadComponent: () => import('./features/auth/verify-email.component').then(m => m.VerifyEmailComponent)
  },
  // ─── 2FA (TÂCHE H) ────────────────────────────────────────────
  {
    path: 'auth/2fa',
    loadComponent: () => import('./features/auth/two-factor.component').then(m => m.TwoFactorComponent)
  },
  {
    path: 'profile/setup-2fa',
    canActivate: [authGuard],
    loadComponent: () => import('./features/auth/setup-2fa.component').then(m => m.Setup2FAComponent)
  },
  // ─── KYC PATIENT (TÂCHE F) ────────────────────────────────────
  {
    path: 'kyc',
    canActivate: [authGuard, roleGuard('patient')],
    loadComponent: () => import('./features/auth/kyc-upload.component').then(m => m.KycUploadComponent)
  },

  // ─── PATIENT ─────────────────────────────────────────────────
  {
    path: 'search',
    canActivate: [authGuard, roleGuard(['patient', 'pharmacien', 'admin', 'super_admin'])],
    loadComponent: () => import('./features/search/search.component').then(m => m.SearchComponent)
  },
  {
    path: 'pharmacy/:id',
    canActivate: [authGuard],
    loadComponent: () => import('./features/search/pharmacy-detail.component').then(m => m.PharmacyDetailComponent)
  },
  {
    path: 'profile',
    canActivate: [authGuard],
    loadComponent: () => import('./features/profile/profile.component').then(m => m.ProfileComponent)
  },
  {
    path: 'profile/activity',
    canActivate: [authGuard],
    loadComponent: () => import('./features/profile/my-activity.component').then(m => m.MyActivityComponent)
  },
  {
    path: 'dashboard',
    canActivate: [authGuard, roleGuard('patient')],
    loadComponent: () => import('./features/dashboard/patient-dashboard.component').then(m => m.PatientDashboardComponent)
  },

  // ─── PHARMACIEN ───────────────────────────────────────────────
  {
    path: 'pharmacien/dashboard',
    canActivate: [authGuard, roleGuard('pharmacien')],
    loadComponent: () => import('./features/pharmacien/dashboard.component').then(m => m.PharmacienDashboardComponent)
  },
  {
    path: 'pharmacien/stocks',
    canActivate: [authGuard, roleGuard('pharmacien')],
    loadComponent: () => import('./features/pharmacien/stocks.component').then(m => m.StocksComponent)
  },
  {
    path: 'pharmacien/stocks/quick',
    canActivate: [authGuard, roleGuard('pharmacien')],
    loadComponent: () => import('./features/pharmacien/quick-update.component').then(m => m.QuickUpdateComponent)
  },
  {
    path: 'pharmacien/stocks/import',
    canActivate: [authGuard, roleGuard('pharmacien')],
    loadComponent: () => import('./features/pharmacien/import-csv.component').then(m => m.ImportCsvComponent)
  },
  {
    path: 'pharmacien/alerts',
    canActivate: [authGuard, roleGuard('pharmacien')],
    loadComponent: () => import('./features/pharmacien/my-alerts.component').then(m => m.MyAlertsComponent)
  },
  {
    path: 'pharmacien/profile',
    canActivate: [authGuard, roleGuard('pharmacien')],
    loadComponent: () => import('./features/pharmacien/pharmacien-profile.component').then(m => m.PharmacienProfileComponent)
  },

  // ─── ADMIN ───────────────────────────────────────────────────
  {
    path: 'admin/dashboard',
    canActivate: [authGuard, roleGuard(['admin', 'super_admin'])],
    loadComponent: () => import('./admin/dashboard/admin-dashboard.component').then(m => m.AdminDashboardComponent)
  },
  {
    path: 'admin/users',
    canActivate: [authGuard, roleGuard(['admin', 'super_admin'])],
    loadComponent: () => import('./admin/users/users-list.component').then(m => m.UsersListComponent)
  },
  {
    path: 'admin/users/create',
    canActivate: [authGuard, roleGuard(['admin', 'super_admin'])],
    loadComponent: () => import('./admin/users/user-create.component').then(m => m.UserCreateComponent)
  },
  {
    path: 'admin/users/:id',
    canActivate: [authGuard, roleGuard(['admin', 'super_admin'])],
    loadComponent: () => import('./admin/users/user-detail.component').then(m => m.UserDetailComponent)
  },
  {
    path: 'admin/pharmacies',
    canActivate: [authGuard, roleGuard(['admin', 'super_admin'])],
    loadComponent: () => import('./admin/pharmacies/pharmacies-admin.component').then(m => m.PharmaciesAdminComponent)
  },
  {
    path: 'admin/verifications',
    canActivate: [authGuard, roleGuard(['admin', 'super_admin'])],
    loadComponent: () => import('./admin/pharmacies/verification.component').then(m => m.VerificationComponent)
  },
  {
    path: 'admin/logs/connections',
    canActivate: [authGuard, roleGuard(['admin', 'super_admin'])],
    loadComponent: () => import('./admin/logs/connection-logs.component').then(m => m.ConnectionLogsComponent)
  },
  {
    path: 'admin/logs/audit',
    canActivate: [authGuard, roleGuard('super_admin')],
    loadComponent: () => import('./admin/logs/audit-logs.component').then(m => m.AuditLogsComponent)
  },
  {
    path: 'admin/reports',
    canActivate: [authGuard, roleGuard(['admin', 'super_admin'])],
    loadComponent: () => import('./admin/reports/data-reports.component').then(m => m.DataReportsComponent)
  },
  {
    path: 'admin/stats',
    canActivate: [authGuard, roleGuard(['admin', 'super_admin'])],
    loadComponent: () => import('./admin/stats/stats.component').then(m => m.StatsComponent)
  },
  {
    path: 'admin/alertes',
    canActivate: [authGuard, roleGuard(['admin', 'super_admin'])],
    loadComponent: () => import('./admin/alertes/alertes.component').then(m => m.AlertesComponent)
  },
  // ─── ADMIN KYC (TÂCHE F) ─────────────────────────────────────
  {
    path: 'admin/kyc',
    canActivate: [authGuard, roleGuard(['admin', 'super_admin'])],
    loadComponent: () => import('./admin/kyc/kyc-admin.component').then(m => m.KycAdminComponent)
  },

  // ─── CARTE INTERACTIVE ────────────────────────────────────
  {
    path: 'map',
    canActivate: [authGuard, roleGuard(['patient', 'pharmacien', 'admin', 'super_admin'])],
    loadComponent: () => import('./features/map/pharmacy-map.component').then(m => m.PharmacyMapComponent)
  },

  // ─── ERREURS ─────────────────────────────────────────────────
  { path: '404', loadComponent: () => import('./features/auth/not-found.component').then(m => m.NotFoundComponent) },
  { path: '500', loadComponent: () => import('./features/auth/server-error.component').then(m => m.ServerErrorComponent) },
  { path: '**', redirectTo: '/404' }
];
