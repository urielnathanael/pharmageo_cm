# HANDOVER — PharmaGeo CM
**Auteur : Nathanael Ketsiam | Mis à jour : 11 Avril 2026 | Version : 2.0**
**Stack : Python 3.12 + FastAPI | Angular 19 | MySQL/MariaDB | Capacitor Android**
**Référence skills : pharmafind_skill.md + pharmafind_structure.md + pharmafind_python_angular.md**

---

## 1. CE QUE LE CLIENT ATTEND

PharmaGeo CM est une **passerelle** entre patients camerounais et pharmacies partenaires.

**Pour le patient :** rechercher un médicament → voir les pharmacies proches en stock sur une carte → connaître l'état du trafic pour y aller.

**Pour la pharmacie :** s'inscrire, être validée par un admin, synchroniser ses stocks via API ou CSV, gérer ses alertes depuis un dashboard.

**Notre rôle = passerelle uniquement.** Nous n'interférons pas avec le stock interne ni la relation patient-pharmacien.

---

## 2. ARCHITECTURE EN PLACE

### Backend (FastAPI + Python 3.12) — préfixe `/api/v1/`
```
backend/app/
├── core/
│   ├── config.py        → Settings Pydantic
│   ├── database.py      → SQLAlchemy + Loguru
│   └── security.py      → JWT, bcrypt, génération clés API ⭐ NOUVEAU
├── schemas/             → Schémas Pydantic séparés ⭐ NOUVEAU
│   ├── auth.py, user.py, pharmacie.py, search.py, common.py
├── models/models.py     → Tous les modèles SQLAlchemy
├── routers/
│   ├── auth.py          → /api/v1/auth/...
│   ├── users.py         → /api/v1/users/...
│   ├── me.py            → /api/v1/users/me (alias profil) ⭐ NOUVEAU
│   ├── pharmacies.py    → /api/v1/pharmacies/...
│   ├── pharmacien.py    → /api/v1/pharmacien/... ⭐ NOUVEAU
│   ├── admin_stats.py   → /api/v1/admin/stats + alertes ⭐ NOUVEAU
│   ├── search.py        → /api/v1/search
│   ├── traffic.py       → /api/v1/traffic/...
│   ├── logs.py          → /api/v1/logs/...
│   ├── pharmacy_api.py  → /api/v1/pharmacy-api/...
│   ├── profile.py       → /api/v1/profile/me
│   └── ws.py            → WebSocket /ws/{user_id}
└── services/
    ├── audit_service.py          → Logs immuables
    ├── connection_log_service.py → Logs connexion
    ├── user_management_service.py → CRUD users
    ├── notification_service.py   → AfricasTalking SMS
    └── ws_manager.py             → WebSocket manager
```

### Frontend (Angular 19 Standalone)
```
frontend/src/app/
├── core/
│   ├── guards/          → authGuard + roleGuard
│   ├── interceptors/    → JWT injection + refresh auto (isRefreshing flag)
│   ├── models/          → user.model.ts, pharmacy.model.ts (types alignés)
│   └── services/        → auth, search, traffic, websocket, user-admin...
├── features/
│   ├── auth/            → login, register, forgot/reset password
│   ├── search/          → recherche + carte Leaflet
│   ├── pharmacien/      → dashboard, stocks, alertes, CSV
│   ├── dashboard/       → patient dashboard
│   └── profile/         → profil + activité
├── admin/               → dashboard, users, pharmacies, logs, stats
└── layout/              → header + footer
```

### Base de données (14 tables + 2 vues)
`users`, `pharmacies`, `medications`, `pharmacy_stocks`, `audit_logs`, `connection_logs`, `refresh_tokens`, `password_reset_tokens`, `stock_alerts`, `search_logs`, `pharmacy_api_keys`, `traffic_logs`, `prescriptions`, `data_error_reports`

---

## 3. CORRECTIONS APPLIQUÉES — Toutes les sessions

### Session 1 — Corrections bloquantes
| # | Correction | Fichier |
|---|---|---|
| 1 | Suppression `models/user.py` (doublon fatal User) | `models/models.py` |
| 2 | `table=` → `table_name=` dans audit_service | `pharmacies.py`, `pharmacy_api.py` |
| 3 | Rotation refresh token | `auth.service.ts` |
| 4 | Logout envoie le refresh_token dans body | `auth.service.ts` |
| 5 | Validation JWT_SECRET_KEY au démarrage | `main.py` |
| 6 | CORS par environnement | `main.py` |
| 7 | `isRefreshing` flag anti-boucle refresh | `auth.interceptor.ts` |
| 8 | `id: string` → `id: number` | `user.model.ts`, `pharmacy.model.ts` |
| 9 | `get_optional_user` pour routes publiques | `rate_limiter.py`, `search.py` |

### Session 2 — Structure et endpoints manquants
| # | Correction/Ajout | Fichier(s) |
|---|---|---|
| 10 | `app/schemas/` créé (auth, user, pharmacie, search, common) | `schemas/*.py` |
| 11 | `app/core/security.py` centralisé | `security.py` |
| 12 | Router `pharmacien.py` — dashboard/stats, stocks, CSV, alertes | `pharmacien.py` |
| 13 | Router `admin_stats.py` — /admin/stats/dashboard, /admin/alertes | `admin_stats.py` |
| 14 | Router `me.py` — /users/me, change-password, connection-logs | `me.py` |
| 15 | Préfixe `/api/v1/` sur tous les routers | `main.py` |
| 16 | `environment.ts` → `apiUrl` pointe sur `/api/v1` | `environment.ts` |
| 17 | `search.service.ts` type `SearchApiResponse` aligné backend | `search.service.ts` |
| 18 | `user-admin.service.ts` `patch` → `post` (verbe HTTP correct) | `user-admin.service.ts` |
| 19 | `full_name` + `deactivate()` ajoutés dans User | `models/models.py` |

---

## 4. CE QUI RESTE À FAIRE

### Priorité haute
| # | Tâche |
|---|---|
| A | Initialiser Alembic (migrations versionnées) — **RÈGLE 11 skills** |
| B | Supprimer `venv/` et `dist/` du git (`.gitignore`) |
| C | Validation email à l'inscription (champ `is_verified` non activé) |
| D | Afficher timestamp "stock vérifié à [heure]" sur les résultats |

### Priorité moyenne (Phase 2)
| # | Tâche |
|---|---|
| E | Tables DB manquantes : `user_identities`, `consent_logs`, `security_alerts` |
| F | Workflow KYC complet (upload CNI → validation admin) |
| G | Anti-double inscription par numéro de téléphone |
| H | 2FA (pyotp) pour admins et pharmaciens |
| I | Ghost Admin (table isolée, CLI only) |

### Priorité basse (Phase 3)
| # | Tâche |
|---|---|
| J | Celery + Redis pour tâches async (sync, emails, backup) |
| K | Tests pytest complets (auth, search, stocks) |
| L | APK Android via Capacitor |
| M | Documentation Swagger enrichie (descriptions endpoints) |

---

## 5. COMPTES DE TEST

> ⚠️ MOT DE PASSE DE DÉVELOPPEMENT UNIQUEMENT — changer avant production

| Rôle | Email | Mot de passe |
|---|---|---|
| super_admin | superadmin@pharmageo.cm | Test1234! |
| admin | admin@pharmageo.cm | Test1234! |
| pharmacien | pharm.yaounde@pharmageo.cm | Test1234! |
| pharmacien | pharm.douala@pharmageo.cm | Test1234! |
| patient | patient1@gmail.com | Test1234! |

---

## 6. LANCER LE PROJET

```bash
# Backend
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001
# API → http://127.0.0.1:8001
# Swagger → http://127.0.0.1:8001/api/docs

# Frontend (node_modules déjà installés)
cd frontend
ng serve
# App → http://localhost:4200

# Base de données
# Importer dans phpMyAdmin XAMPP : database/pharmageo_cm.sql
```

---

## 7. CHECKLIST PRODUCTION

```
BLOQUANTS :
☐ Initialiser Alembic (migrations versionnées)
☐ Générer JWT_SECRET_KEY réelle (openssl rand -hex 32)
☐ Changer TOUS les mots de passe de test
☐ Supprimer venv/ et dist/ du git

SÉCURITÉ :
☐ HTTPS (Let's Encrypt — nginx.conf déjà prêt)
☐ Activer PRODUCTION=true dans .env
☐ Configurer AfricasTalking SMS (remplacer mode console)
☐ Tester restauration depuis backup

FONCTIONNALITÉS CORE :
☐ Validation email à l'inscription
☐ KYC pharmacies (upload CNI + validation admin)
☐ 2FA admins et pharmaciens
```

---

*HANDOVER.md v2.0 — PharmaGeo CM — Généré par Expert PharmaFind (18 ans)*
*Référence : pharmafind_skill.md + pharmafind_structure.md + pharmafind_python_angular.md*

**Auteur : Nathanael Ketsiam | Mis à jour : 10 Avril 2026 | Version : 1.0**
**Stack : Python 3.12 + FastAPI | Angular 17 | MySQL/MariaDB | Capacitor Android**

---

## 1. CE QUE LE CLIENT ATTEND — Vision du projet

### Résumé en une phrase
PharmaGeo CM est une **passerelle** entre les patients camerounais et les pharmacies partenaires : le patient cherche un médicament, la plateforme lui indique la pharmacie la plus proche ayant le stock, l'affiche sur une carte et lui donne les informations de trafic pour y aller.

### Les 4 fonctionnalités attendues par le client

**Pour le patient (utilisateur lambda) :**
- Rechercher un médicament par nom commercial, DCI ou alias (ex : "Doliprane" → Paracétamol)
- Voir les pharmacies ayant le médicament en stock, triées par distance GPS
- Voir la pharmacie affichée sur une carte interactive
- Savoir s'il risque des embouteillages en allant à cette pharmacie (info trafic temps réel)

**Pour la pharmacie partenaire :**
- S'inscrire sur la plateforme et soumettre une demande de partenariat
- Lier son API interne à PharmaGeo CM pour synchroniser les stocks en temps réel
- Gérer ses stocks depuis un dashboard dédié (mise à jour manuelle ou import CSV)
- Recevoir des alertes quand un stock est bas ou en rupture

**Pour l'administrateur (nous = passerelle) :**
- Valider ou rejeter les demandes d'inscription des pharmacies
- Superviser tous les utilisateurs, les logs, les stocks et les alertes
- Avoir une traçabilité complète de toutes les actions (audit immuable)

**Notre rôle = passerelle uniquement :**
- Nous NE gérons PAS les stocks internes des pharmacies (c'est leur SI)
- Nous NE faisons PAS de paiement ni de commande en ligne
- Nous NE traitons PAS les ordonnances médicales
- Nous NE stockons PAS de données médicales personnelles du patient
- Nous AGRÉGEONS et NORMALISONS les données de stock venant des APIs partenaires

---

## 2. ARCHITECTURE — Ce qui est en place

### Backend (FastAPI + Python 3.12)
```
backend/app/
├── core/
│   ├── config.py          → Settings Pydantic (JWT, DB, CORS, Maps, Backup)
│   └── database.py        → Engine SQLAlchemy + Loguru logger
├── models/
│   └── models.py          → TOUS les modèles (User, Pharmacy, Stock, Logs...)
├── routers/
│   ├── auth.py            → Login, logout, register, refresh, reset password
│   ├── users.py           → CRUD utilisateurs (admin)
│   ├── pharmacies.py      → Inscription, vérification, liste
│   ├── pharmacy_api.py    → Clés API pharmacies partenaires
│   ├── search.py          → Recherche médicaments + géolocalisation
│   ├── traffic.py         → Informations trafic (Google Maps Directions)
│   ├── profile.py         → Profil utilisateur connecté
│   ├── logs.py            → Consultation logs (admin)
│   └── ws.py              → WebSocket temps réel (alertes stock)
├── services/
│   ├── audit_service.py         → Log toutes les actions sensibles (DB + Loguru)
│   ├── connection_log_service.py → Log connexions/déconnexions
│   ├── user_management_service.py → Logique métier CRUD users
│   ├── notification_service.py  → SMS AfricasTalking ou console
│   └── ws_manager.py            → Gestionnaire WebSocket
└── utils/
    └── rate_limiter.py    → SlowAPI + JWT helpers + RBAC guards
```

### Frontend (Angular 17 Standalone)
```
frontend/src/app/
├── core/
│   ├── guards/         → authGuard + roleGuard
│   ├── interceptors/   → JWT injection + refresh auto
│   ├── models/         → User, Pharmacy interfaces
│   └── services/       → auth, api, search, traffic, websocket, toast...
├── features/
│   ├── auth/           → login, register, forgot/reset password, landing
│   ├── search/         → recherche médicament + carte + détail pharmacie
│   ├── pharmacien/     → dashboard, stocks, quick-update, import CSV, alertes
│   ├── dashboard/      → dashboard patient
│   └── profile/        → profil + activité
├── admin/
│   ├── dashboard/      → dashboard admin
│   ├── users/          → liste, création, détail, édition
│   ├── pharmacies/     → liste + vérification
│   ├── logs/           → logs connexion + audit
│   ├── reports/        → rapports
│   ├── stats/          → statistiques
│   └── alertes/        → gestion alertes
└── layout/             → header + footer
```

### Base de données (13 tables)
| Table | Rôle |
|---|---|
| `users` | Tous les comptes (soft delete, blacklist, brute-force) |
| `pharmacies` | Pharmacies géolocalisées (pending/verified/rejected) |
| `medications` | Catalogue médicaments (DCI, aliases, FULLTEXT) |
| `pharmacy_stocks` | Stock par pharmacie/médicament (prix FCFA) |
| `audit_logs` | Journal immuable toutes actions (INSERT ONLY) |
| `connection_logs` | Login, logout, échecs, verrous |
| `refresh_tokens` | Tokens JWT refresh avec révocation |
| `password_reset_tokens` | Tokens reset mot de passe (2h expiration) |
| `stock_alerts` | Alertes bas stock / rupture / réapprovisionnement |
| `search_logs` | Historique recherches (purge 90j) |
| `pharmacy_api_keys` | Clés API pour intégration pharmacies ⭐ |
| `traffic_logs` | Historique calculs d'itinéraire trafic ⭐ |
| `prescriptions` | Ordonnances uploadées par patients |

### Rôles RBAC en place
| Niveau | Rôle | Accès |
|---|---|---|
| 1 | `super_admin` | Accès total, audit logs, gestion rôles |
| 2 | `admin` | Gestion users, pharmacies, logs connexion, exports |
| 3 | `pharmacien` | Dashboard stocks, alertes, profil, import CSV, clés API |
| 4 | `patient` | Recherche, carte, profil, activité personnelle |

---

## 3. INCOHÉRENCES RÉSOLUES — Ce qui a déjà été corrigé

Ces problèmes ont été identifiés et documentés. Certains ont été corrigés dans des sprints précédents, d'autres sont listés en Section 4 (à corriger maintenant).

| # | Problème identifié | Statut |
|---|---|---|
| 1 | Tous les mots de passe utilisateurs avaient des hash bcrypt incorrects | ✅ Corrigé (reset_all_passwords.py) |
| 2 | L'endpoint `/auth/login` retournait un format de réponse incohérent entre frontend et backend | ✅ Corrigé (format `{success, data, message}` unifié) |
| 3 | Import manquant `from __future__ import annotations` causant erreur Pydantic ForwardRef avec `Body()` | ✅ Corrigé dans auth.py |
| 4 | Tables `pharmacy_api_keys` et `traffic_logs` absentes du schéma initial | ✅ Ajoutées (scripts/add_missing_tables.py) |
| 5 | Token `device_push_token` absent de la table users | ✅ Ajouté (migrate_device_push_token.py) |
| 6 | Router conflicts entre endpoints nommés et `/{user_id}` dans users.py | ✅ Corrigé (exports et /search avant /{user_id}) |

---

## 4. CE QUI DOIT ÊTRE CORRIGÉ — Bugs et incohérences actives

### 🔴 CRITIQUE 1 — Double définition du modèle `User` (bug fatal au démarrage)

**Fichiers concernés :** `backend/app/models/models.py` ET `backend/app/models/user.py`

Les deux fichiers définissent une classe `User` avec `__tablename__ = "users"`. SQLAlchemy lève une erreur de mapping ou utilise la mauvaise classe selon l'ordre d'import.

**Correction :**
- Supprimer `backend/app/models/user.py`
- Fusionner les méthodes manquantes dans `models/models.py` : ajouter `full_name` property et `deactivate()` method

```python
# À AJOUTER dans models/models.py → class User:
@property
def full_name(self) -> str:
    return f"{self.first_name} {self.last_name}"

def deactivate(self, reason: str | None = None) -> None:
    self.is_active = False
    self.updated_at = datetime.now(timezone.utc)
```

---

### 🔴 CRITIQUE 2 — Paramètre `table=` incorrect dans `pharmacies.py`

**Fichiers concernés :** `backend/app/routers/pharmacies.py`

`audit_service.log_action()` attend le paramètre `table_name=` mais `pharmacies.py` appelle `table=`. Les logs de pharmacies ne tracent jamais la table concernée.

**Correction :** Remplacer dans pharmacies.py :
```python
# AVANT (faux) :
audit_service.log_action(..., table="pharmacies", ...)

# APRÈS (correct) :
audit_service.log_action(..., table_name="pharmacies", ...)
```

---

### 🔴 CRITIQUE 3 — Bug de rotation refresh token dans Angular

**Fichier concerné :** `frontend/src/app/core/services/auth.service.ts`

Le backend fait une rotation du refresh token (l'ancien est révoqué, un nouveau est créé). Le frontend ne sauvegarde pas le nouveau refresh token retourné → au prochain appel de refresh, le token envoyé est révoqué → déconnexion forcée.

**Correction dans `auth.service.ts` :**
```typescript
refreshToken(): Observable<ApiResponse<any>> {
  const refresh = localStorage.getItem(this.REFRESH_KEY);
  return this.api.post<any>('/auth/refresh', { refresh_token: refresh }).pipe(
    tap(res => {
      if (res.success) {
        localStorage.setItem(this.ACCESS_KEY, res.data.access_token);
        // LIGNE MANQUANTE — à ajouter :
        if (res.data.refresh_token) {
          localStorage.setItem(this.REFRESH_KEY, res.data.refresh_token);
        }
      }
    })
  );
}
```

---

### 🔴 CRITIQUE 4 — Logout Angular n'envoie pas le refresh token

**Fichier concerné :** `frontend/src/app/core/services/auth.service.ts`

Le backend `/auth/logout` attend `{ refresh_token: string }` dans le body pour révoquer le token. Le frontend envoie `{}` → le refresh token n'est jamais révoqué en base. N'importe qui ayant intercepté le refresh token peut continuer à l'utiliser après déconnexion.

**Correction dans `auth.service.ts` :**
```typescript
logout(): void {
  const refresh = localStorage.getItem(this.REFRESH_KEY);
  // AVANT : this.api.post('/auth/logout', {}).subscribe();
  // APRÈS :
  this.api.post('/auth/logout', { refresh_token: refresh }).subscribe();
  localStorage.removeItem(this.ACCESS_KEY);
  localStorage.removeItem(this.REFRESH_KEY);
  localStorage.removeItem(this.USER_KEY);
  this.currentUser.set(null);
  this.router.navigate(['/login']);
}
```

---

### 🟠 STRUCTUREL 1 — JWT stocké en localStorage (risque XSS)

**Fichier concerné :** `frontend/src/app/core/services/auth.service.ts`

Les tokens JWT (access + refresh) sont en `localStorage`, accessible par tout script JavaScript, y compris en cas d'attaque XSS.

**Correction recommandée :** Migrer le refresh token vers un `httpOnly cookie` géré côté FastAPI. À défaut : utiliser `sessionStorage` pour l'access token (disparaît à la fermeture de l'onglet).

---

### 🟠 STRUCTUREL 2 — Pas de validation JWT_SECRET_KEY au démarrage

**Fichier concerné :** `backend/app/main.py`

Si le `.env` n'est pas configuré, l'application démarre avec la valeur placeholder comme clé JWT. Les tokens générés seront signés avec une clé invalide ou prévisible.

**Correction dans `main.py` :**
```python
# Ajouter après setup_logger() :
if len(settings.JWT_SECRET_KEY) < 32 or "REMPLACER" in settings.JWT_SECRET_KEY:
    logger.critical("JWT_SECRET_KEY invalide ou non configurée. Arrêt.")
    import sys; sys.exit(1)
```

---

### 🟠 STRUCTUREL 3 — CORS trop permissif en production

**Fichier concerné :** `backend/app/main.py`

`allow_methods=["*"]` et `allow_headers=["*"]` ne doivent jamais partir en production.

**Correction :** Restreindre dans `config.py` selon `PRODUCTION` flag.

---

### 🟠 STRUCTUREL 4 — Pas d'Alembic (migrations manuelles)

Le schéma est géré par un dump SQL phpMyAdmin. Toute modification de modèle en production nécessite une intervention manuelle. À initier avant le premier déploiement serveur.

---

### 🟠 STRUCTUREL 5 — `venv/` et `dist/` commités dans le projet

- `backend/venv/` → environnement Python Windows (400+ fichiers inutiles)
- `frontend/dist/` → build compilé Angular

Ces dossiers ne se versionnent jamais. À ajouter au `.gitignore` et supprimer du suivi git.

---

### 🟡 VIGILANCE 1 — Validation email absente à l'inscription patient

Le champ `is_verified` existe sur `User` mais n'est jamais activé pour les patients après inscription. N'importe qui peut créer un compte avec un faux email.

---

### 🟡 VIGILANCE 2 — Timestamp "fraîcheur" du stock absent des résultats de recherche

Les résultats de recherche ne montrent pas l'heure de dernière mise à jour du stock. Le client patient peut penser que l'information est en temps réel alors qu'elle peut avoir plusieurs heures. Le champ `updated_at` de `pharmacy_stocks` existe → il faut l'exposer dans la réponse de recherche.

---

### 🟡 VIGILANCE 3 — `api_secret_hash` utilise SHA-256 simple

SHA-256 sans sel n'est pas suffisant pour stocker un secret API. Utiliser bcrypt ou HMAC-SHA256 avec un sel stocké séparément.

---

## 5. CE QUI RESTE À FAIRE — Fonctionnalités non encore implémentées

### Phase 2 — Fonctionnalités core manquantes

| # | Fonctionnalité | Module | Priorité |
|---|---|---|---|
| F1 | **Algorithme de recherche géolocalisé complet** — Haversine + tri distance + filtre stock > 0 | `search.py` | 🔴 HAUTE |
| F2 | **Affichage carte interactive** — Leaflet.js ou Google Maps avec marqueurs pharmacies | Angular `search` | 🔴 HAUTE |
| F3 | **Couche d'abstraction API pharmacie** — Adaptateur qui normalise les formats d'APIs tierces | Nouveau service | 🔴 HAUTE |
| F4 | **Webhook réception stock temps réel** — Endpoint POST que les pharmacies appellent pour syncer | `pharmacy_api.py` | 🔴 HAUTE |
| F5 | **Info trafic sur itinéraire** — Intégration Google Maps Directions API + fallback heure de pointe | `traffic.py` | 🟠 MOYENNE |
| F6 | **Validation email à l'inscription** — Envoi email + activation compte | `auth.py` | 🟠 MOYENNE |
| F7 | **Import CSV stocks pharmacien** — Parse + validation + bulk update stock | `pharmacien` | 🟠 MOYENNE |
| F8 | **Dashboard patient** — Historique recherches, pharmacies favorites | `dashboard` | 🟡 BASSE |
| F9 | **Notifications push mobile** — Capacitor Firebase push + `device_push_token` | `notification_service` | 🟡 BASSE |
| F10 | **Rapport DataErrorReport** — Traitement signalements d'erreurs patients | `admin/reports` | 🟡 BASSE |

### Phase 3 — Infrastructure et déploiement

| # | Tâche | Priorité |
|---|---|---|
| I1 | Initialiser Alembic et générer la migration initiale | 🔴 HAUTE |
| I2 | Configurer Nginx + SSL Let's Encrypt (nginx.conf déjà présent) | 🔴 HAUTE |
| I3 | Configurer Docker Compose pour le déploiement (docker-compose.yml déjà présent) | 🟠 MOYENNE |
| I4 | Configurer le cron backup automatique (scripts/cron_setup.sh déjà présent) | 🟠 MOYENNE |
| I5 | Build et test APK Android via Capacitor | 🟡 BASSE |
| I6 | Configurer AfricasTalking SMS en production (remplacer mode console) | 🟡 BASSE |

---

## 6. COMPTES DE TEST — Environnement de développement

> ⚠️ CES MOTS DE PASSE SONT RÉSERVÉS AU DÉVELOPPEMENT. Les changer OBLIGATOIREMENT avant toute mise en production.

| Rôle | Email | Mot de passe | Nom |
|---|---|---|---|
| super_admin | superadmin@pharmageo.cm | Test1234! | Nathan Ketsiam |
| admin | admin@pharmageo.cm | Test1234! | Marie Ngono |
| pharmacien | pharm.yaounde@pharmageo.cm | Test1234! | Paul Mbarga (Yaoundé) |
| pharmacien | pharm.douala@pharmageo.cm | Test1234! | Sophie Bikele (Douala) |
| patient | patient1@gmail.com | Test1234! | Jean Fotso |
| patient | patient2@yahoo.fr | Test1234! | Awa Nkolo |
| patient | patient3@outlook.com | Test1234! | Eric Talla |

**Lancer le backend :**
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001
# API disponible sur : http://127.0.0.1:8001
# Docs Swagger : http://127.0.0.1:8001/docs
```

**Lancer le frontend :**
```bash
cd frontend
npm install
ng serve
# App disponible sur : http://localhost:4200
```

**Importer la base de données :**
```bash
# Via phpMyAdmin (XAMPP) → importer : database/pharmageo_cm.sql
# Ou via CLI :
mysql -u root -p < database/pharmageo_cm.sql
```

**Lancer un backup manuel :**
```bash
cd backend
python scripts/backup.py
```

---

## 7. VARIABLES D'ENVIRONNEMENT REQUISES

Fichier : `backend/.env` — copier depuis `.env.example` et compléter :

| Variable | Obligatoire | Description |
|---|---|---|
| `DATABASE_URL` | ✅ | mysql+pymysql://user:pass@host:port/pharmageo_cm |
| `JWT_SECRET_KEY` | ✅ | Min 32 chars — générer : `openssl rand -hex 32` |
| `GOOGLE_MAPS_API_KEY` | ✅ prod | Requis pour la fonctionnalité trafic |
| `AFRICASTALKING_API_KEY` | ✅ prod | Requis pour SMS (optionnel en dev) |
| `FRONTEND_URL` | ✅ | URL du frontend (CORS) |
| `ADMIN_EMAIL` | ✅ | Pour les alertes de backup échoué |

---

## 8. CHECKLIST AVANT MISE EN PRODUCTION

```
CORRECTIONS BLOQUANTES :
☐ Supprimer models/user.py et fusionner dans models/models.py
☐ Corriger table= → table_name= dans pharmacies.py
☐ Corriger rotation refresh token dans auth.service.ts
☐ Corriger envoi refresh_token dans logout Angular

SÉCURITÉ :
☐ Générer une vraie JWT_SECRET_KEY (openssl rand -hex 32)
☐ Changer TOUS les mots de passe de test
☐ Restreindre CORS (methods et headers spécifiques)
☐ Migrer tokens vers httpOnly cookies ou sessionStorage
☐ Ajouter validation JWT_SECRET_KEY au démarrage

INFRASTRUCTURE :
☐ Initialiser Alembic
☐ Supprimer venv/ et dist/ du git
☐ Configurer Nginx + SSL
☐ Configurer cron backup (cron_setup.sh)
☐ Tester restauration depuis backup

FONCTIONNALITÉS CORE :
☐ Algorithme recherche géolocalisé (Haversine)
☐ Carte interactive (marqueurs pharmacies)
☐ Adaptateur API pharmacie (couche normalisation)
☐ Webhook réception stock temps réel
☐ Validation email à l'inscription
```

---

*HANDOVER.md — PharmaGeo CM — Généré par QODER — 10 Avril 2026*
*Référence méthodologique : QODER_SKILL.md (racine du projet)*
