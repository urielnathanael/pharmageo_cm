# PharmaGeo CM — v7 Changelog
**Auteur : Nathanael Ketsiam | Avril 2026**

---

## 🐛 Bug Fix 1 — Search 500 Internal Server Error

**Fichier :** `backend/app/routers/search.py`

**Cause :** `text().label("distance_km")` → SQLAlchemy `TextClause` n'implémente pas `.label()` → `NotImplementedError`

**Fix :**
```python
# ❌ v4 — NotImplementedError ligne 311
from sqlalchemy import text
haversine_formula = text("(6371.0 * ACOS(...))")
db.query(..., haversine_formula.label("distance_km"))

# ✅ v7 — Fonctionne correctement
from sqlalchemy import literal_column
haversine = literal_column("(6371.0 * ACOS(LEAST(1.0, ...)))")
db.query(..., haversine.label("distance_km"))
```

`literal_column()` retourne un `ColumnClause` (hérite de `ColumnElement`) qui implémente pleinement `.label()`, `.asc()`, et les comparaisons `<=` et `>`.

`LEAST(1.0, ...)` ajouté pour éviter `ACOS()` hors du domaine [-1,1] sur valeurs limites GPS.

---

## 🐛 Bug Fix 2 — Admin 404 (users / pharmacies / logs)

**Fichier :** `backend/app/main.py`

**Cause :** Double préfixe — les routers ont déjà `prefix="/users"`, `prefix="/pharmacies"`, `prefix="/logs"` déclarés dans leurs fichiers respectifs. En les montant avec `prefix=f"{API_V1}/users"` dans `main.py`, FastAPI construit `/api/v1/users/users` → 404.

**Fix :**
```python
# ❌ v4 — double préfixe → /api/v1/users/users (404)
app.include_router(users.router,      prefix=f"{API_V1}/users")
app.include_router(logs.router,       prefix=f"{API_V1}/logs")
app.include_router(pharmacies.router, prefix=f"{API_V1}/pharmacies")

# ✅ v7 — prefix API_V1 seul → /api/v1/users ✓
app.include_router(users.router,      prefix=API_V1)
app.include_router(logs.router,       prefix=API_V1)
app.include_router(pharmacies.router, prefix=API_V1)
```

---

## 🎨 Amélioration Design — "Bamiléké Glass" Design System

**Fichier :** `frontend/src/styles.scss`

### Avant (v4)
- Police : Inter (générique)
- Couleurs : palette Obsidian standard
- Stat cards : simples rectangles avec bordure colorée
- Dashboard pharmacien : 3 cartes sur fond vide

### Après (v7)
- **Polices :** Syne (display, expressif) + DM Sans (corps, lisible)
- **Palette :** Vert forêt profond (`#2fe8a2`) + Ambre kola (`#f5a623`) — identité camerounaise
- **Fond :** radial-gradient texturé subtil
- **Stat cards :** barre accent top + glow ambiant + flèche reveal au hover
- **Animations :** pulse (statut actif), spin (sync pharmacien)
- **Glass header :** backdrop-filter blur sur la navigation

### Interfaces redessinées
| Interface | Avant | Après |
|-----------|-------|-------|
| Admin Dashboard | 6 cartes emoji + 4 boutons plats | Hero banner + stat cards avec arrows + quick actions avec icônes colorées |
| Pharmacien Dashboard | 3 cartes sur fond noir vide | Hero + 3 stats + navigation iOS-style + barre top médicaments |
| Search | Barre + résultats fonctionnels | Même structure, CSS entièrement reécrit : glassmorphism, barre accent latérale, actions colorées |
| Quick Update | Formulaire basique | Inputs stylisés, indicateur dirty, save-bar sticky refaite |
| Header | Inter, liens plats | Syne + DM Sans, active states verts, badge rôles colorés |
| Logs / Users | Tables génériques | Avatars initiales, badges rôles colorés, dropdown élégant, pagination green |

### Compatibilité
Tous les anciens tokens CSS (ex: `--pg-surface-container`, `--pg-on-surface-muted`, `--pg-background`) sont mappés vers les nouveaux via `:root` aliases → les composants inline en TypeScript continuent de fonctionner sans modification.

---

## 📁 Structure v7

```
pharmageo_v7/
├── backend/               ← v4 complet + 2 fichiers corrigés
│   └── app/
│       ├── main.py        ✅ FIX 404
│       └── routers/
│           └── search.py  ✅ FIX 500
└── frontend/              ← v4 complet + design system v7
    └── src/
        ├── styles.scss               ✅ Nouveau design system
        └── app/
            ├── admin/dashboard/      ✅ Redesigné
            ├── features/pharmacien/  ✅ Redesigné
            ├── features/search/      ✅ CSS refait
            ├── admin/users/          ✅ CSS refait
            ├── admin/logs/           ✅ CSS refait
            └── layout/header/        ✅ CSS refait
```
