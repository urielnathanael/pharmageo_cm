# ============================================================
# PharmaGeo CM — CORRECTIONS APPLIQUÉES
# Date    : Avril 2026
# Auteur  : Nathanael Ketsiam
# ============================================================

## ORDRE D'APPLICATION OBLIGATOIRE

### ÉTAPE 1 — Migration SQL (UNE SEULE FOIS)
Exécuter dans MySQL / phpMyAdmin :
```sql
SOURCE database/migration_add_device_push_token.sql;
```
**Pourquoi** : La colonne `device_push_token` manquait dans la table `users`
→ provoquait une erreur 500 sur chaque tentative de connexion.

---

### ÉTAPE 2 — Démarrer le backend
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload
```

### ÉTAPE 3 — Démarrer le frontend
```bash
cd frontend
npm install
ng serve --port 4200
```

---

## RÉSUMÉ DES BUGS CORRIGÉS

| Fichier | Bug | Symptôme | Correction |
|---------|-----|----------|------------|
| `backend/app/utils/rate_limiter.py` | `from __future__ import annotations` | Erreur 500/422 sur /auth/login | Suppression de la directive |
| `backend/app/routers/auth.py` | Idem | Erreur 500/422 sur /auth/login | Suppression de la directive |
| `database/` | Colonne `device_push_token` absente | Erreur 500 MySQL colonne inconnue | Migration SQL fournie |
| `backend/app/routers/pharmacies.py` | `table=` au lieu de `table_name=` | Erreur silencieuse sur audit_service | Paramètre corrigé |
| `backend/app/routers/pharmacy_api.py` | Idem + stockage API key dans mauvais champ | Authentification API pharmacie cassée | Utilisation de la table `pharmacy_api_keys` |
| `backend/app/routers/pharmacy_api.py` | `PharmacyAPIKey` non importé | ImportError au démarrage | Import ajouté |
| `backend/app/routers/search.py` | `get_current_user` obligatoire sur recherche | Les utilisateurs non connectés ne pouvaient pas chercher | `get_optional_user` (HTTPBearer auto_error=False) |
| `backend/app/routers/logs.py` | `actor.full_name` inexistant | AttributeError sur export PDF | `actor.first_name + actor.last_name` |
| `frontend/src/app/core/services/auth.service.ts` | Refresh token non sauvegardé après rotation | Déconnexion forcée à l'expiration | `localStorage.setItem(REFRESH_KEY, ...)` ajouté |
| `frontend/src/app/core/services/auth.service.ts` | `logout()` n'envoyait pas le token au backend | Token non révoqué en base | `refresh_token` ajouté dans le body du logout |

---

## COMPTES DE TEST (base de données seed)

| Email | Mot de passe | Rôle |
|-------|-------------|------|
| superadmin@pharmageo.cm | Test1234! | super_admin |
| admin@pharmageo.cm | Test1234! | admin |
| pharm.yaounde@pharmageo.cm | Test1234! | pharmacien |
| pharm.douala@pharmageo.cm | Test1234! | pharmacien |
| patient1@gmail.com | Test1234! | patient |

---

## VARIABLES D'ENVIRONNEMENT REQUISES (backend/.env)

```env
DATABASE_URL=mysql+pymysql://root:@localhost:3306/pharmageo_cm?charset=utf8mb4
JWT_SECRET_KEY=REMPLACER_PAR_openssl_rand_hex_32   # OBLIGATOIRE
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7
NOTIFICATION_CHANNEL=console
MAX_LOGIN_ATTEMPTS=5
LOCKOUT_DURATION_MINUTES=15
FRONTEND_URL=http://localhost:4200
LOG_LEVEL=INFO
LOG_DIR=logs
BACKUP_DIR=backups
GOOGLE_MAPS_API_KEY=                # Laisser vide pour mode fallback
```
