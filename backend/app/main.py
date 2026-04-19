# ============================================================
# PharmaGeo CM — Point d'entrée FastAPI
# Fichier    : backend/app/main.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.3 | Avril 2026
# FIX        : Correction duplication de préfixes routers (404)
# ============================================================

import sys

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.core.config import settings
from app.core.database import setup_logger
from app.routers import (
    auth, logs, pharmacies, pharmacy_api,
    profile, search, traffic, users, ws,
)
from app.routers import pharmacien, admin_stats, me
from app.routers import kyc, two_factor, verify_email
from app.routers import reports
from app.utils.rate_limiter import limiter

setup_logger()

from loguru import logger as _logger

if len(settings.JWT_SECRET_KEY) < 32 or "REMPLACER" in settings.JWT_SECRET_KEY:
    _logger.critical(
        "JWT_SECRET_KEY invalide ou non configurée. "
        "Générez une clé avec : openssl rand -hex 32"
    )
    sys.exit(1)

_logger.info("✅ JWT_SECRET_KEY validée — démarrage PharmaGeo CM v1.3")

app = FastAPI(
    title       = "PharmaGeo CM API",
    description = "API de géolocalisation pharmaceutique en temps réel au Cameroun",
    version     = "1.3.0",
    contact     = {"name": "Nathanael Ketsiam"},
    docs_url    = "/api/docs"  if not settings.PRODUCTION else None,
    redoc_url   = "/api/redoc" if not settings.PRODUCTION else None,
    openapi_url = "/api/openapi.json",
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

if settings.PRODUCTION:
    _cors_origins = [settings.FRONTEND_URL]
    _cors_methods = ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]
    _cors_headers = ["Authorization", "Content-Type", "Accept", "X-Requested-With"]
else:
    _cors_origins = [
        settings.FRONTEND_URL,
        "http://localhost:4200",
        "http://localhost:3000",
        "http://127.0.0.1:4200",
        "http://127.0.0.1:3000",
    ]
    _cors_methods = ["*"]
    _cors_headers = ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins     = _cors_origins,
    allow_credentials = True,
    allow_methods     = _cors_methods,
    allow_headers     = _cors_headers,
)

API_V1 = "/api/v1"

# ── Chaque router déclare déjà son propre prefix (ex: prefix="/auth").
# ── On passe uniquement API_V1 ici pour éviter la duplication de préfixe
# ── (ex: /api/v1/auth/auth/login → 404). Règle : prefix=API_V1 TOUJOURS.
# ── Authentification
app.include_router(auth.router,         prefix=API_V1,                   tags=["Auth"])

# ── Utilisateurs (admin) — router prefix = /users → final: /api/v1/users
app.include_router(users.router,        prefix=API_V1,                   tags=["Users"])
app.include_router(me.router,           prefix=API_V1,                   tags=["Mon profil"])

# ── Logs & Audit — router prefix = /logs → final: /api/v1/logs/connections etc.
app.include_router(logs.router,         prefix=API_V1,                   tags=["Logs"])

# ── Profil utilisateur — router prefix = /profile → final: /api/v1/profile
app.include_router(profile.router,      prefix=API_V1,                   tags=["Profile"])

# ── Recherche médicaments
app.include_router(search.router,       prefix=API_V1,                   tags=["Search"])

# ── Pharmacies — router prefix = /pharmacies → final: /api/v1/pharmacies
app.include_router(pharmacies.router,   prefix=API_V1,                   tags=["Pharmacies"])

# ── Espace Pharmacien — router prefix = /pharmacien → final: /api/v1/pharmacien
app.include_router(pharmacien.router,   prefix=API_V1,                   tags=["Pharmacien"])

# ── Intégration API Pharmacies — router prefix = /pharmacy-api
app.include_router(pharmacy_api.router, prefix=API_V1,                   tags=["Pharmacy API"])

# ── Trafic & Itinéraires — router prefix = /traffic
app.include_router(traffic.router,      prefix=API_V1,                   tags=["Traffic"])

# ── Stats & Alertes Admin — router prefix = /admin
app.include_router(admin_stats.router,  prefix=API_V1,                   tags=["Admin Stats"])

# ── WebSocket
app.include_router(ws.router,           tags=["WebSocket"])

# ── Phase 2
app.include_router(verify_email.router, prefix=API_V1,                   tags=["Auth"])
app.include_router(kyc.router,          prefix=API_V1,                   tags=["KYC"])
app.include_router(two_factor.router,   prefix=API_V1,                   tags=["2FA"])
app.include_router(reports.router,      prefix=API_V1,                   tags=["Reports"])

if settings.GHOST_ENABLED:
    from app.routers import ghost as _ghost_router
    app.include_router(_ghost_router.router)
    _logger.warning(
        "⚠️  GHOST ADMIN ACTIVÉ — Route d'urgence disponible. "
        "Désactiver après usage (GHOST_ENABLED=false)"
    )


@app.get("/health", tags=["System"])
async def health():
    from app.services.ws_manager import manager
    return {
        "status":         "ok",
        "app":            "PharmaGeo CM",
        "version":        "1.3.0",
        "api_prefix":     API_V1,
        "environment":    "production" if settings.PRODUCTION else "development",
        "ws_connections": manager.active_connections_count,
    }


@app.get(f"{API_V1}/health", tags=["System"])
async def health_v1():
    return await health()


@app.get("/", include_in_schema=False)
async def root_redirect():
    return RedirectResponse(url="/api/docs")


@app.get("/doc",  include_in_schema=False)
@app.get("/docs", include_in_schema=False)
async def docs_redirect():
    return RedirectResponse(url="/api/docs")


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    from loguru import logger
    logger.exception(f"Erreur non gérée : {exc}")
    return JSONResponse(
        status_code = 500,
        content     = {"detail": "Erreur interne. Veuillez réessayer."},
    )
