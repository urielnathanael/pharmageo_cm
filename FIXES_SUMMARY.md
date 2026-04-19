# PharmaGeo CM — Corrections appliquées
**Auteur corrections : Claude | Date : Avril 2026**

---

## 🔴 ERREURS BLOQUANTES — Backend

### `backend/app/core/database.py`
- Ajout de `get_async_session()` (async generator) requis par `auth.py`
- Ajout du moteur async `create_async_engine` avec `aiomysql`
- Ajout de `AsyncSessionLocal` avec `async_sessionmaker`

### `backend/requirements.txt`
- Ajout de `aiomysql==0.2.0` (driver MySQL async)

---

## 🔴 ERREURS BLOQUANTES — Frontend

### `core/guards/auth.guard.ts`
- `roleGuard(requiredRole: string | string[])` → `roleGuard(...requiredRoles: string[])`
- Permet l'appel avec plusieurs arguments : `roleGuard('admin', 'super_admin')`

### `core/interceptors/error.interceptor.ts`
- Suppression du `ToastService` dupliqué (conflit TS2395/TS2440)
- Réécriture en `HttpInterceptorFn` fonctionnel (Angular 19)

### `app.config.ts`
- Mise à jour pour utiliser `errorInterceptor` fonctionnel via `withInterceptors([])`
- `AuthInterceptor` conservé en class-based via `withInterceptorsFromDi()`

### `core/models/pharmacy.model.ts`
- Ajout de l'interface `Stock` (utilisée par stocks.component et pharmacy-detail)
- Ajout des champs manquants sur `Pharmacy` : `address?`, `whatsapp_number?`, `is_verified?`

### `core/services/search.service.ts`
- Ajout de `getRecentSearches()` et `addRecentSearch()` (utilisés par patient-dashboard)

### `admin/dashboard/admin-dashboard.component.scss`
- `@import '../../styles/tokens.scss'` → `@use '../../../../styles/tokens' as *`
- Chemin relatif corrigé (admin/dashboard/ → src/styles/)

### `features/map/pharmacy-map.component.scss`
- `$spacing-xl + 280px` → `calc(#{$spacing-xl} + 280px)` (unités incompatibles)

---

## 🟠 WARNINGS — Angular Compiler

### `admin/dashboard/admin-dashboard.component.ts`
- Suppression de `SkeletonLoaderComponent` non utilisé dans le template
- `loadAllWidgets(): void` → retourne maintenant un `Observable` avec `catchError`
  pour être utilisable dans `switchMap()` sans erreur TS2322

### `admin/dashboard/components/kpi-card/kpi-card.component.ts`
- Suppression de `RouterLink` non utilisé dans le template
- Commentaire `// Color variants` → `/* Color variants */` (CSS valide)

### `admin/logs/audit-logs.component.ts`
- Suppression de `NgFor`, `NgIf` (template utilise `@for`/`@if` Angular 17+)
- Ajout de `DecimalPipe` (utilisé via pipe `| number` dans le template)
- 25 sélecteurs CSS `&--xxx` invalides → `&:is(.classe--xxx)` :
  - Badges rôles : `--patient`, `--pharmacien`, `--admin`, `--super_admin`, `--default`
  - Badges actions : `--CREATE`, `--UPDATE`, `--DELETE`, `--LOGIN`, `--LOGOUT`,
    `--AUTH_FAIL`, `--EXPORT`, `--ARCHIVE`, `--SECURITY`, `--OTHER`
  - Modificateurs UI : `--active`, `--placeholder`, `--old`, `--new`, `--empty`,
    `--green`, `--red`

### `features/search/search.component.ts`
- Suppression de `NgFor`, `NgIf` (template utilise `@for`/`@if` Angular 17+)

### `admin/users/user-create.component.ts`
- `error: (err) =>` → `error: (err: unknown) =>`

### `admin/dashboard/components/donut-chart-widget/donut-chart-widget.component.ts`
- `label: (ctx) =>` → `label: (ctx: { dataIndex: number }) =>`

---

## 🟡 WARNINGS — Sass Déprécié

### `features/map/pharmacy-map.component.scss` (4 occurrences)
- `lighten($color-border, 10%)` → `#4e6d8c`
- `lighten($color-primary, 5%)` → `#33d9ad`
- `lighten($color-primary, 10%)` → `#4adab5` (× 3 occurrences)

### `features/map/pharmacy-detail-modal.component.scss` (2 occurrences)
- `lighten($color-border, 10%)` → `#4e6d8c`
- `lighten($color-primary, 10%)` → `#4adab5`

---

## 🟡 WARNINGS — Chemins d'import incorrects (map components)

### `features/map/pharmacy-map.component.ts`
- `from '../services/pharmacy.service'` → `from '../../core/services/pharmacy.service'`
- `from '../services/geolocation.service'` → `from '../../core/services/geolocation.service'`
- Import de `Map` (conflit avec JS natif) → variable renommée `leafletMap`
- Import de `MarkerClusterGroup` (absent de `@types/leaflet`) → type `any`
- Import de `leaflet.markercluster` retiré (plugin non installé)
- `private markers = new Map<>()` → `private markersMap = new Map<>()`
- Callbacks subscribe typés : `(pharmacies: Pharmacy[])`, `(location: GeolocationCoordinates)`, `(err: unknown)`

### `features/map/pharmacy-detail-modal.component.ts`
- `from '../services/pharmacy.service'` → `from '../../core/services/pharmacy.service'`
- `from '../services/reservation.service'` → `from '../../core/services/reservation.service'`
- Callbacks subscribe typés : `(data: any)`, `(medications: any[])`, `(reservation: any)`, `(err: unknown)`, `(msg: string | null)`

---

## 📦 Installation après corrections

```bash
# Backend
cd backend
pip install -r requirements.txt   # installe aiomysql==0.2.0
uvicorn app.main:app --reload --port 8001

# Frontend
cd frontend
npm install                        # installe chart.js et toutes dépendances
ng serve                           # doit compiler sans erreur bloquante
```

---

## ⚠️ Note : leaflet.markercluster
Si vous souhaitez réactiver les clusters de marqueurs sur la carte :
```bash
npm install leaflet.markercluster @types/leaflet.markercluster
```
Puis ré-activer les imports dans `pharmacy-map.component.ts`.
