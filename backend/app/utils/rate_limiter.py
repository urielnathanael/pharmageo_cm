# ============================================================
# PharmaGeo CM — Rate limiter (slowapi) + sécurité JWT/RBAC
# Fichier    : backend/app/utils/rate_limiter.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# ============================================================

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Callable

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from loguru import logger
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.models.models import User, UserRole
from app.core.security import (
    create_access_token as _create_access,
    create_refresh_token as _create_refresh,
    decode_token as _decode_token
)


# ════════════════════════════════════════════════════════════════════════════
# Rate Limiter — slowapi
# ════════════════════════════════════════════════════════════════════════════

limiter = Limiter(key_func=get_remote_address)

# Décorateurs réutilisables — à appliquer sur les routes FastAPI
# Exemples d'usage :
#   @router.post("/login")
#   @limiter.limit("5/minute")
#   async def login(request: Request, ...): ...

LOGIN_RATE_LIMIT          = "5/minute"          # POST /auth/login
REGISTER_RATE_LIMIT       = "3/hour"            # POST /auth/register
FORGOT_PASSWORD_RATE_LIMIT= "3/hour"            # POST /auth/forgot-password


# ════════════════════════════════════════════════════════════════════════════
# JWT — proxies vers app.core.security pour compatibilité
# ════════════════════════════════════════════════════════════════════════════

def create_access_token(data: dict) -> str:
    """Crée un access token JWT via security core."""
    subject = str(data.pop("sub", ""))
    return _create_access(subject=subject, extra=data)


def create_refresh_token(data: dict) -> str:
    """Crée un refresh token JWT via security core."""
    subject = str(data.pop("sub", ""))
    return _create_refresh(subject=subject, extra=data)


def decode_token(token: str) -> dict:
    """Décode et valide un token JWT via security core."""
    payload = _decode_token(token)
    if payload is None:
        raise JWTError("Token invalide ou expiré (via security core)")
    return payload


# ════════════════════════════════════════════════════════════════════════════
# Dépendances FastAPI — authentification
# ════════════════════════════════════════════════════════════════════════════

_bearer          = HTTPBearer(auto_error=True)
_bearer_optional = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    """
    Dépendance FastAPI : extrait et valide le Bearer token,
    retourne l'utilisateur actif correspondant.
    """
    credentials_exception = HTTPException(
        status_code = status.HTTP_401_UNAUTHORIZED,
        detail      = "Token invalide ou expiré.",
        headers     = {"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = decode_token(credentials.credentials)
        user_id: int | None = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = db.query(User).filter(
        User.id         == int(user_id),
        User.deleted_at == None,        # noqa: E711
    ).first()

    if user is None:
        raise credentials_exception

    if not user.is_active:
        raise HTTPException(
            status_code = status.HTTP_401_UNAUTHORIZED,
            detail      = "Compte désactivé. Contactez l'administrateur.",
        )

    if user.is_blacklisted:
        raise HTTPException(
            status_code = status.HTTP_403_FORBIDDEN,
            detail      = f"Votre compte est suspendu. Raison: {user.blacklist_reason}",
        )

    return user


def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """Alias explicite — utilisé dans les routes qui nécessitent juste un user connecté."""
    return current_user


def get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_optional),
    db: Session = Depends(get_db),
) -> User | None:
    """
    Dépendance pour les routes PUBLIQUES qui peuvent recevoir un token optionnel.
    Retourne l'utilisateur si un token valide est présent, None sinon.
    Ne lève JAMAIS d'exception — permet aux anonymes d'utiliser la route.

    Usage :
        current_user: User | None = Depends(get_optional_user)
    """
    if credentials is None or not credentials.credentials:
        return None
    try:
        payload = decode_token(credentials.credentials)
        user_id = payload.get("sub")
        if user_id is None:
            return None
    except JWTError:
        return None

    user = db.query(User).filter(
        User.id         == int(user_id),
        User.deleted_at == None,   # noqa: E711
        User.is_active  == True,   # noqa: E712
    ).first()

    if user is None or user.is_blacklisted:
        return None

    return user


# ════════════════════════════════════════════════════════════════════════════
# RBAC — contrôle d'accès basé sur les rôles
# ════════════════════════════════════════════════════════════════════════════

def role_required(*roles: UserRole) -> Callable:
    """
    Factory de dépendance FastAPI pour le RBAC.

    RÈGLE ABSOLUE : comparer avec UserRole.X (enum), JAMAIS avec la string "X".

    Usage :
        @router.get("/admin")
        async def admin_only(user = Depends(role_required(UserRole.ADMIN, UserRole.SUPER_ADMIN))):
            ...
    """
    async def dependency(
        current_user: User = Depends(get_current_user),
    ) -> User:
        # Comparaison enum-to-enum — JAMAIS string
        if current_user.role not in roles:
            logger.warning(
                f"[RBAC] Accès refusé : user={current_user.email} "
                f"role={current_user.role} | requis={[r.value for r in roles]}"
            )
            raise HTTPException(
                status_code = status.HTTP_403_FORBIDDEN,
                detail      = "Permissions insuffisantes pour cette action.",
            )
        return current_user

    return dependency


def get_client_ip(request: Request) -> str:
    """Extrait l'IP réelle du client (gère X-Forwarded-For pour les proxies)."""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def get_user_agent(request: Request) -> str | None:
    """Extrait le User-Agent de la requête."""
    return request.headers.get("User-Agent")
