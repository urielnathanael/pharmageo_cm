# ============================================================
# PharmaGeo CM — Router Ghost Admin (Route fantôme)
# Fichier    : backend/app/routers/ghost.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
#
# ⚠️  ROUTE ULTRA-SECRÈTE ⚠️
# Ce router est chargé UNIQUEMENT si GHOST_ENABLED=true dans .env
# L'URL contient un token secret dans le chemin (non devinable)
# En cas d'échec d'authentification : toujours répondre 404
# (ne pas révéler l'existence de cette route)
#
# Conformité : pharmafind_structure.md PARTIE 3
# RÈGLE 4 Ghost Admin : invisible de toutes les interfaces web
# ============================================================

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel

from app.core.ghost import authentifier_ghost, creer_session_ghost
from app.utils.rate_limiter import get_client_ip

router = APIRouter(include_in_schema=False)  # Exclu du Swagger/OpenAPI


class GhostLoginRequest(BaseModel):
    password:  str
    totp_code: str


@router.post(
    "/sys-emergency-access-{url_token}",
    include_in_schema=False,
)
async def ghost_login(
    url_token: str,
    body:      GhostLoginRequest,
    request:   Request,
):
    """
    Point d'accès Ghost Admin d'urgence.

    URL secrète — token dans le chemin (GHOST_URL_TOKEN dans .env)
    Authentification 3 facteurs : URL token + mot de passe + TOTP

    En cas d'échec → 404 (jamais 401/403 pour ne pas révéler l'existence)
    """
    ip = get_client_ip(request)

    success = authentifier_ghost(
        url_token  = url_token,
        password   = body.password,
        totp_code  = body.totp_code,
        ip_address = ip,
    )

    if not success:
        # TOUJOURS retourner 404 — ne jamais révéler que cette route existe
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    session = creer_session_ghost(ip)

    return {
        "success": True,
        "data":    session,
        "message": session["warning"],
    }
