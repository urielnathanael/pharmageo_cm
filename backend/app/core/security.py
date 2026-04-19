# ============================================================
# PharmaGeo CM — Sécurité JWT & Crypto
# Fichier    : backend/app/core/security.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# ============================================================

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
from jose import JWTError, jwt

from app.core.config import settings

logger = logging.getLogger(__name__)

# ── Constantes ────────────────────────────────────────────────────────────────
ACCESS_TOKEN_EXPIRE_MINUTES: int = settings.ACCESS_TOKEN_EXPIRE_MINUTES
REFRESH_TOKEN_EXPIRE_DAYS:   int = settings.REFRESH_TOKEN_EXPIRE_DAYS
TWO_FA_TEMP_EXPIRE_MINUTES:  int = 5
ALGORITHM:                   str = settings.JWT_ALGORITHM


# ════════════════════════════════════════════════════════════════════════════
# Mot de passe (bcrypt)
# ════════════════════════════════════════════════════════════════════════════

def hash_password(plain: str) -> str:
    """Hash le mot de passe avec bcrypt (cost=12)."""
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    """Vérifie le mot de passe de manière sécurisée (timing-safe)."""
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:
        return False


# ════════════════════════════════════════════════════════════════════════════
# JWT Access Token
# ════════════════════════════════════════════════════════════════════════════

def create_access_token(
    subject: str,
    extra: dict[str, Any] | None = None,
    expires_delta: timedelta | None = None,
) -> str:
    """
    Génère un JWT access token signé HS256.

    Payload :
    - sub  : user_id (str)
    - role : user.role.value
    - email: user.email
    - exp  : expiration timestamp
    - iat  : issued at
    - type : 'access'
    """
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    payload: dict[str, Any] = {
        "sub":  subject,
        "exp":  expire,
        "iat":  datetime.now(timezone.utc),
        "type": "access",
    }
    if extra:
        payload.update(extra)

    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=ALGORITHM)


def create_refresh_token(
    subject: str,
    extra: dict[str, Any] | None = None,
    expires_delta: timedelta | None = None,
) -> str:
    """
    Génère un JWT refresh token signé HS256.
    """
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    )
    payload: dict[str, Any] = {
        "sub":  subject,
        "exp":  expire,
        "iat":  datetime.now(timezone.utc),
        "type": "refresh",
    }
    if extra:
        payload.update(extra)

    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=ALGORITHM)


def create_two_fa_temp_token(user_id: int, email: str) -> str:
    """
    Génère un token temporaire pour la validation 2FA (5 min).
    Distinct du token d'accès complet — rôle limité à 'two_fa_pending'.
    """
    expire = datetime.now(timezone.utc) + timedelta(minutes=TWO_FA_TEMP_EXPIRE_MINUTES)
    payload: dict[str, Any] = {
        "sub":   str(user_id),
        "email": email,
        "exp":   expire,
        "iat":   datetime.now(timezone.utc),
        "type":  "two_fa_pending",
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token: str) -> dict[str, Any] | None:
    """
    Décode et valide un JWT.
    Retourne le payload dict ou None si invalide/expiré.
    """
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[ALGORITHM])
        # Refuser les tokens 2FA comme des tokens d'accès complets
        if payload.get("type") == "two_fa_pending":
            return None
        return payload
    except JWTError as exc:
        logger.debug("JWT decode error: %s", exc)
        return None


def decode_two_fa_temp_token(token: str) -> dict[str, Any] | None:
    """Décode spécifiquement un token temporaire 2FA."""
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("type") != "two_fa_pending":
            return None
        return payload
    except JWTError:
        return None
