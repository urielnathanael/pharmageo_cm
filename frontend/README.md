# PharmaGeo CM — Frontend Angular 17
**Auteur : Nathanael Ketsiam | Version : 1.0 | Avril 2026**

Plateforme de géolocalisation de médicaments au Cameroun.

---

## 🚀 Installation et démarrage

### Prérequis
- Node.js 18+ (LTS)
- npm 9+
- Angular CLI 17 : `npm install -g @angular/cli@17`

### Installation
```bash
cd frontend
npm install
```

### Démarrage en développement
```bash
ng serve
# Accessible sur http://localhost:4200
```

### Build production
```bash
ng build --configuration=production
# Sortie dans dist/pharmageo-cm/
```

### Vérifier la taille du bundle
```bash
ng build --stats-json
# Vérifier que le bundle initial < 500KB gzippé
```

---

## 📁 Structure du projet

```
src/
├── environments/
│   ├── environment.ts          # Dev (localhost:8001)
│   └── environment.prod.ts     # Prod (api.pharmageo.cm)
├── app/
│   ├── app.component.ts        # Composant racine
│   ├── app.config.ts           # Bootstrap Angular
│   ├── app.routes.ts           # Toutes les routes (lazy loading)
│   ├── core/
│   │   ├── models/
│   │   │   ├── user.model.ts
│   │   │   └── pharmacy.model.ts
│   │   ├── services/
│   │   │   ├── api.service.ts          # HTTP générique
│   │   │   ├── auth.service.ts         # Auth JWT
│   │   │   ├── user-admin.service.ts   # Gestion utilisateurs
│   │   │   ├── search.service.ts       # Recherche médicaments
│   │   │   ├── print.service.ts        # PDF + CSV (jsPDF)
│   │   │   ├── offline.service.ts      # Cache offline
│   │   │   └── toast.service.ts        # Notifications
│   │   ├── guards/
│   │   │   └── auth.guard.ts           # authGuard + roleGuard
│   │   └── interceptors/
│   │       └── auth.interceptor.ts     # JWT + refresh auto
│   ├── layout/
│   │   ├── header/                     # Navigation adaptée au rôle
│   │   └── footer/                     # Disclaimer médical + liens
│   ├── features/
│   │   ├── auth/                       # Login, Register, Landing, pages statiques
│   │   ├── search/                     # Carte Leaflet + recherche médicaments
│   │   ├── dashboard/                  # Dashboard patient
│   │   ├── profile/                    # Profil + activité de connexion
│   │   └── pharmacien/                 # Dashboard, stocks, mise à jour rapide
│   ├── admin/
│   │   ├── dashboard/                  # Dashboard admin
│   │   ├── users/                      # CRUD utilisateurs complet
│   │   ├── logs/                       # Logs connexions + audit
│   │   ├── pharmacies/                 # Gestion + vérification
│   │   ├── reports/                    # Rapports données
│   │   ├── stats/                      # Statistiques
│   │   └── alertes/                    # Alertes système
│   └── shared/
│       └── components/
│           ├── toast/                  # Notifications 4s
│           ├── loading-spinner/        # Overlay plein écran
│           ├── skeleton-loader/        # card | list | table
│           ├── empty-state/            # Liste vide + CTA
│           └── connectivity-banner/    # Offline/slow indicator
├── styles.scss                         # Styles globaux partagés
├── index.html
├── main.ts
└── manifest.webmanifest                # PWA manifest
```

---

## 🔑 Comptes de test

| Rôle        | Email                    | Rôle        |
|-------------|--------------------------|-------------|
| Super Admin | superadmin@pharmageo.cm  | super_admin |
| Admin       | admin@pharmageo.cm       | admin       |
| Pharmacien  | pharmacie@pharmageo.cm   | pharmacien  |
| Patient     | patient@pharmageo.cm     | patient     |

*(Créer via le backend FastAPI ou le panneau Super Admin)*

---

## 🗺️ Routes principales

| Path                        | Rôle requis           | Description                    |
|-----------------------------|-----------------------|-------------------------------|
| `/`                         | Public                | Landing page                  |
| `/login`                    | Public                | Connexion                     |
| `/register`                 | Public                | Inscription                   |
| `/search`                   | Connecté              | Recherche médicaments + carte |
| `/pharmacy/:id`             | Connecté              | Détail pharmacie              |
| `/dashboard`                | patient               | Dashboard patient             |
| `/profile`                  | Connecté              | Mon profil                    |
| `/profile/activity`         | Connecté              | Historique connexions         |
| `/pharmacien/dashboard`     | pharmacien            | Dashboard pharmacien          |
| `/pharmacien/stocks`        | pharmacien            | Gestion stocks                |
| `/pharmacien/stocks/quick`  | pharmacien            | Mise à jour rapide            |
| `/admin/dashboard`          | admin, super_admin    | Dashboard admin               |
| `/admin/users`              | admin, super_admin    | Liste utilisateurs            |
| `/admin/logs/connections`   | admin, super_admin    | Journal connexions            |
| `/admin/logs/audit`         | super_admin           | Journal audit                 |

---

## 🛠️ Technologies utilisées

- **Angular 17+** — Standalone components, Signals, Lazy loading
- **Leaflet.js** — Carte OpenStreetMap (chargé dynamiquement)
- **jsPDF + jspdf-autotable** — Export PDF côté client
- **SCSS** — Styles sans framework CSS tiers
- **PWA** — Service Worker Angular (@angular/service-worker)

---

## ⚙️ Variables d'environnement

Modifier `src/environments/environment.ts` pour le développement :

```typescript
export const environment = {
  production: false,
  apiUrl: 'http://localhost:8001',  // ← URL du backend FastAPI
  // ...
};
```

---

## 📱 Compatibilité mobile

Testé et optimisé pour :
- Tecno Spark (Android 10+)
- Samsung Galaxy A-series
- Écrans 360px — 480px (mobile Cameroun)
- Connexions 3G/4G MTN, Orange Cameroun

---

## 📋 Checklist qualité

- ✅ Standalone components Angular 17
- ✅ Lazy loading sur toutes les routes
- ✅ environment.ts (jamais de localhost hardcodé)
- ✅ Timeout 15s + retry 2x sur erreurs réseau
- ✅ Boutons ≥ 48px (doigt mobile)
- ✅ Texte ≥ 16px sur mobile
- ✅ RBAC : authGuard + roleGuard sur toutes les routes protégées
- ✅ Toast sur toutes les actions utilisateur
- ✅ Skeleton loader pendant les appels API
- ✅ Empty state si liste vide
- ✅ Bannière offline/slow connexion
- ✅ Disclaimer médical sur les pages résultats
- ✅ PWA : service worker + manifest
- ✅ Export PDF via jsPDF
- ✅ Export CSV UTF-8 BOM

---

*PharmaGeo CM — © 2026 Nathanael Ketsiam — Tous droits réservés*
