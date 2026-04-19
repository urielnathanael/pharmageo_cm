# PharmaGeo CM — Backend

**Auteur : Nathanael Ketsiam | Version 1.0 | Avril 2026**

Application de géolocalisation pharmaceutique en temps réel au Cameroun.

---

## Stack technique

| Composant | Technologie |
|-----------|-------------|
| Backend   | Python 3.11 + FastAPI + Uvicorn (port 8000) |
| Base de données | MySQL 8 / MariaDB (XAMPP, port 3306) — utf8mb4 |
| Auth      | JWT (access 30min + refresh 7j) + bcrypt via passlib |
| Logs      | Loguru (fichiers rotatifs) + table `audit_logs` |
| Notifications | Console (dev) → AfricasTalking SMS (prod) |

---

## Structure du projet

```
pharmageo_cm/
├── backend/
│   ├── app/
│   │   ├── core/
│   │   │   ├── config.py          # Pydantic Settings + lru_cache
│   │   │   └── database.py        # Engine SQLAlchemy + Loguru setup
│   │   ├── models/
│   │   │   ├── user.py            # User + UserRole enum
│   │   │   └── models.py          # 11 autres modèles ORM
│   │   ├── routers/
│   │   │   ├── auth.py            # Login, logout, register, refresh
│   │   │   ├── users.py           # CRUD + blacklist + exports
│   │   │   └── logs.py            # Audit + connexions + stats
│   │   ├── services/
│   │   │   ├── audit_service.py           # Point central de traçabilité
│   │   │   ├── connection_log_service.py  # Journal des connexions
│   │   │   ├── notification_service.py    # Console / AfricasTalking
│   │   │   └── user_management_service.py # CRUD + exports PDF/Excel/CSV
│   │   ├── utils/
│   │   │   └── rate_limiter.py    # JWT + RBAC + slowapi
│   │   └── main.py                # Point d'entrée FastAPI
│   ├── scripts/
│   │   ├── backup.py              # Backup MySQL automatique
│   │   ├── cleanup.py             # Nettoyage quotidien
│   │   └── cron_setup.sh          # Configuration cron Linux
│   ├── tests/
│   │   ├── conftest.py
│   │   ├── test_user_management.py
│   │   ├── test_connection_logs.py
│   │   └── test_auth_security.py
│   ├── logs/                      # Fichiers Loguru (auto-créé)
│   ├── backups/                   # Backups MySQL (auto-créé)
│   ├── uploads/                   # Fichiers uploadés
│   ├── requirements.txt
│   ├── pytest.ini
│   └── .env.example
└── database/
    ├── schema.sql                 # DDL complet — 12 tables
    └── seed_data.sql              # Données de test réalistes
```

---

## Installation

### 1. Prérequis

- Python 3.11+
- XAMPP (MySQL 8 / MariaDB sur port 3306)
- `mysqldump` dans le PATH (pour les backups)

### 2. Cloner et installer

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Linux/Mac
# ou : venv\Scripts\activate    # Windows

pip install -r requirements.txt
```

### 3. Configurer l'environnement

```bash
cp .env.example .env
# Éditer .env et renseigner :
#   JWT_SECRET_KEY=<openssl rand -hex 32>
#   DATABASE_URL=mysql+pymysql://root:@localhost:3306/pharmageo_cm?charset=utf8mb4
```

### 4. Créer la base de données

```bash
# Dans phpMyAdmin ou MySQL CLI :
mysql -u root < ../database/schema.sql
mysql -u root pharmageo_cm < ../database/seed_data.sql
```

### 5. Lancer le serveur

```bash
uvicorn app.main:app --reload --port 8000
```

API disponible sur : http://localhost:8000
Documentation : http://localhost:8000/docs

---

## Endpoints principaux

### Auth (`/auth`)
| Méthode | Endpoint | Description |
|---------|----------|-------------|
| POST | `/auth/register` | Inscription (PATIENT uniquement, CGU obligatoires) |
| POST | `/auth/login` | Connexion (5 tentatives/min/IP) |
| POST | `/auth/logout` | Déconnexion + révocation token |
| POST | `/auth/refresh` | Renouveler l'access token |
| POST | `/auth/forgot-password` | Demande de reset (3/h/IP) |
| POST | `/auth/reset-password` | Réinitialiser le mot de passe |

### Utilisateurs (`/users`) — ADMIN/SUPER_ADMIN
| Méthode | Endpoint | Description |
|---------|----------|-------------|
| GET | `/users` | Liste paginée avec filtres |
| POST | `/users` | Créer un utilisateur |
| GET | `/users/{id}` | Détail d'un utilisateur |
| PUT | `/users/{id}` | Modifier un utilisateur |
| POST | `/users/{id}/activate` | Réactiver un compte |
| POST | `/users/{id}/deactivate` | Désactiver un compte |
| POST | `/users/{id}/blacklist` | Mettre en liste noire |
| POST | `/users/{id}/unblacklist` | Retirer de la liste noire |
| GET | `/users/{id}/history` | Historique complet |
| POST | `/users/{id}/reset-password-admin` | Forcer reset MDP |
| GET | `/users/export/pdf` | Export PDF |
| GET | `/users/export/excel` | Export Excel (.xlsx) |
| GET | `/users/export/csv` | Export CSV UTF-8 BOM |

### Logs (`/logs`)
| Méthode | Endpoint | RBAC | Description |
|---------|----------|------|-------------|
| GET | `/logs/audit` | SUPER_ADMIN | Journal d'audit |
| GET | `/logs/audit/export/pdf` | SUPER_ADMIN | Export PDF (max 30j) |
| GET | `/logs/connections` | ADMIN+ | Journal des connexions |
| GET | `/logs/connections/stats` | ADMIN+ | Statistiques |
| GET | `/logs/my-activity` | Tous | Mon historique (90j) |

---

## Règles absolues

- `datetime.now(timezone.utc)` — JAMAIS `datetime.utcnow()`
- `role_required(UserRole.X)` — JAMAIS `role_required("X")`
- `soft_delete()` uniquement — JAMAIS `db.delete()`
- `price_fcfa = Integer` — jamais Float
- GPS : latitude 1.6–13.1, longitude 8.4–16.2 (bornes Cameroun)
- Entête `Nathanael Ketsiam` dans chaque fichier

---

## Tests

```bash
cd backend
pytest                          # tous les tests
pytest tests/test_auth_security.py -v   # tests auth seulement
pytest --tb=long                # détails complets
```

## Scripts cron (Linux)

```bash
sudo bash scripts/cron_setup.sh
# Configure :
#   02h00 → backup.py  (sauvegarde DB)
#   03h00 → cleanup.py (purge logs/tokens)
#   04h00 dim → rotation logs
```

---

*PharmaGeo CM — Nathanael Ketsiam — 2026*
