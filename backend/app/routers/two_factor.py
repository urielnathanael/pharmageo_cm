# ============================================================
# PharmaGeo CM — Router 2FA TOTP
# Fichier    : backend/app/routers/two_factor.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Description:
#   POST /auth/2fa/setup    → Initier la configuration 2FA (QR code URI)
#   POST /auth/2fa/activate → Confirmer et activer avec le premier code TOTP
#   POST /auth/2fa/verify   → Vérifier code TOTP lors du login étape 2
#   POST /auth/2fa/disable  → Désactiver le 2FA (mot de passe requis)
#   GET  /auth/2fa/status   → État 2FA de l'utilisateur connecté
# RÈGLE 6 skills : 2FA obligatoire pour pharmacies et tous les admins
# ============================================================

from __future__ import annotations

import base64
import io

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.models import User, UserRole, RefreshToken
from app.services import audit_service, connection_log_service
from app.services.two_factor_service import (
    activer_2fa, desactiver_2fa, generer_secret_totp, get_totp_uri,
    is_2fa_requis, verifier_backup_code, verifier_totp,
)
from app.utils.rate_limiter import (
    create_access_token, create_refresh_token, decode_token,
    get_client_ip, get_current_user, get_user_agent,
)

router = APIRouter(prefix="/auth/2fa", tags=["2FA"])


# ── Schémas ───────────────────────────────────────────────────────────────────

class TwoFAActivateRequest(BaseModel):
    secret:           str   # Secret TOTP généré lors du setup
    code_confirmation: str  # Premier code TOTP pour confirmer l'activation


class TwoFAVerifyRequest(BaseModel):
    temp_token: str   # Token temporaire reçu lors du login étape 1
    totp_code:  str   # Code TOTP 6 chiffres ou code de secours


class TwoFADisableRequest(BaseModel):
    mot_de_passe: str


# ════════════════════════════════════════════════════════════════════════════
# GET /auth/2fa/status — État 2FA de l'utilisateur connecté
# ════════════════════════════════════════════════════════════════════════════

@router.get("/status", summary="État 2FA du compte connecté")
async def get_2fa_status(
    current_user: User = Depends(get_current_user),
):
    return {
        "success": True,
        "data": {
            "two_fa_enabled": current_user.two_fa_enabled,
            "is_required":    is_2fa_requis(current_user),
            "role":           current_user.role.value,
        },
        "message": "2FA activé" if current_user.two_fa_enabled else "2FA non activé",
    }


# ════════════════════════════════════════════════════════════════════════════
# POST /auth/2fa/setup — Générer un nouveau secret TOTP + URI QR code
# ════════════════════════════════════════════════════════════════════════════

@router.post("/setup", summary="Initier la configuration 2FA")
async def setup_2fa(
    current_user: User = Depends(get_current_user),
):
    """
    Génère un secret TOTP et retourne l'URI otpauth:// pour le QR code.
    Le secret n'est PAS encore stocké — il le sera uniquement lors de l'activation
    (POST /auth/2fa/activate) après confirmation du premier code.

    L'URI retournée peut être encodée en QR code côté Angular avec une librairie
    comme qrcode ou affichée directement dans Google Authenticator.
    """
    if current_user.two_fa_enabled:
        raise HTTPException(
            status_code = status.HTTP_400_BAD_REQUEST,
            detail      = "Le 2FA est déjà activé sur ce compte.",
        )

    secret_clair = generer_secret_totp()
    totp_uri     = get_totp_uri(current_user, secret_clair)

    # Générer un QR code en base64 si la librairie qrcode est disponible
    qr_base64 = None
    try:
        import qrcode
        from qrcode.image.pure import PyPNGImage
        qr   = qrcode.make(totp_uri, image_factory=PyPNGImage)
        buf  = io.BytesIO()
        qr.save(buf)
        qr_base64 = base64.b64encode(buf.getvalue()).decode()
    except ImportError:
        pass  # qrcode non installé — le frontend génère le QR code depuis l'URI

    return {
        "success": True,
        "data": {
            "secret":   secret_clair,    # À utiliser lors de l'activation
            "totp_uri": totp_uri,        # Pour le QR code
            "qr_base64": qr_base64,      # Image QR code PNG en base64 (si disponible)
            "instructions": (
                "1. Scannez le QR code avec Google Authenticator. "
                "2. Saisissez le code à 6 chiffres dans POST /auth/2fa/activate. "
                "3. Conservez vos codes de secours en lieu sûr."
            ),
        },
        "message": "Secret TOTP généré. Scannez le QR code puis activez le 2FA.",
    }


# ════════════════════════════════════════════════════════════════════════════
# POST /auth/2fa/activate — Confirmer et stocker le secret 2FA
# ════════════════════════════════════════════════════════════════════════════

@router.post("/activate", summary="Activer le 2FA après confirmation")
async def activate_2fa(
    body:         TwoFAActivateRequest,
    request:      Request,
    db:           Session = Depends(get_db),
    current_user: User    = Depends(get_current_user),
):
    """
    Active le 2FA en validant le premier code TOTP.
    Retourne les 8 codes de secours — affichés UNE SEULE FOIS.

    Le secret reçu dans le body doit être celui retourné par POST /auth/2fa/setup.
    Il sera chiffré (Fernet AES-256) avant stockage en base.
    """
    ip = get_client_ip(request)

    if current_user.two_fa_enabled:
        raise HTTPException(
            status_code = status.HTTP_400_BAD_REQUEST,
            detail      = "Le 2FA est déjà activé.",
        )

    try:
        result = activer_2fa(
            db               = db,
            user             = current_user,
            secret_clair     = body.secret,
            code_confirmation= body.code_confirmation,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    audit_service.log_action(
        db          = db,
        user        = current_user,
        action      = "2FA_ACTIVATED",
        table_name  = "users",
        record_id   = current_user.id,
        description = f"2FA activé pour {current_user.email}",
        ip_address  = ip,
    )

    db.commit()

    return {
        "success": True,
        "data":    result,
        "message": "2FA activé avec succès. Conservez vos codes de secours.",
    }


# ════════════════════════════════════════════════════════════════════════════
# POST /auth/2fa/verify — Vérifier le code TOTP lors du login (étape 2)
# ════════════════════════════════════════════════════════════════════════════

@router.post("/verify", summary="Vérifier le code 2FA lors de la connexion")
async def verify_2fa_login(
    body:    TwoFAVerifyRequest,
    request: Request,
    db:      Session = Depends(get_db),
):
    """
    Étape 2 du login pour les comptes avec 2FA activé.
    Le temp_token est le token court (type='2fa_pending') reçu lors du POST /auth/login.
    Retourne les tokens d'accès complets si le code TOTP est valide.
    """
    ip = get_client_ip(request)
    ua = get_user_agent(request)

    # Valider le temp_token
    from jose import JWTError
    try:
        payload = decode_token(body.temp_token)
        if payload.get("type") != "2fa_pending":
            raise HTTPException(status_code=401, detail="Token temporaire invalide.")
        user_id = int(payload["sub"])
    except (JWTError, KeyError, ValueError):
        raise HTTPException(status_code=401, detail="Token temporaire invalide ou expiré.")

    user = db.query(User).filter(
        User.id         == user_id,
        User.is_active  == True,    # noqa: E712
        User.deleted_at == None,    # noqa: E711
    ).first()
    if not user:
        raise HTTPException(status_code=401, detail="Utilisateur introuvable.")

    # Vérifier le code TOTP ou backup code
    if not verifier_totp(user, body.totp_code) and not verifier_backup_code(db, user, body.totp_code):
        connection_log_service.log_login_failed(
            db, user.id, user.email, ip, "totp_invalid", ua
        )
        db.commit()
        raise HTTPException(
            status_code = status.HTTP_401_UNAUTHORIZED,
            detail      = "Code invalide. Vérifiez votre application d'authentification.",
        )

    # Générer les vrais tokens d'accès
    token_payload = {"sub": str(user.id), "email": user.email, "role": user.role.value}
    access_token  = create_access_token(token_payload)
    refresh_token = create_refresh_token(token_payload)

    from datetime import timedelta, timezone
    from app.core.config import settings as _s
    from datetime import datetime as _dt

    db.add(RefreshToken(
        user_id    = user.id,
        token      = refresh_token,
        expires_at = _dt.now(timezone.utc) + timedelta(days=_s.REFRESH_TOKEN_EXPIRE_DAYS),
        ip_address = ip,
    ))

    # Mettre à jour la dernière connexion
    user.last_login_at = _dt.now(timezone.utc)
    user.last_login_ip = ip
    user.login_count   += 1

    connection_log_service.log_login_success(db, user.id, user.email, ip, ua)
    audit_service.log_action(
        db=db, user=user, action="LOGIN_2FA_SUCCESS", table_name="users", record_id=user.id,
        description=f"Connexion 2FA réussie pour {user.email} depuis {ip}",
        ip_address=ip, user_agent=ua,
    )

    db.commit()

    return {
        "success": True,
        "data": {
            "access_token":  access_token,
            "refresh_token": refresh_token,
            "token_type":    "bearer",
            "expires_in":    _s.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            "user": {
                "id":          user.id,
                "email":       user.email,
                "first_name":  user.first_name,
                "last_name":   user.last_name,
                "role":        user.role.value,
                "is_verified": user.is_verified,
            },
        },
        "message": "Connexion réussie (2FA vérifié).",
    }


# ════════════════════════════════════════════════════════════════════════════
# POST /auth/2fa/disable — Désactiver le 2FA
# ════════════════════════════════════════════════════════════════════════════

@router.post("/disable", summary="Désactiver le 2FA")
async def disable_2fa(
    body:         TwoFADisableRequest,
    request:      Request,
    db:           Session = Depends(get_db),
    current_user: User    = Depends(get_current_user),
):
    """
    Désactive le 2FA après vérification du mot de passe.
    Note : pour les admins et pharmaciens, le 2FA est fortement recommandé.
    """
    ip = get_client_ip(request)

    if not current_user.two_fa_enabled:
        raise HTTPException(status_code=400, detail="Le 2FA n'est pas activé.")

    try:
        desactiver_2fa(db, current_user, body.mot_de_passe)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    audit_service.log_action(
        db          = db,
        user        = current_user,
        action      = "2FA_DISABLED",
        table_name  = "users",
        record_id   = current_user.id,
        description = f"2FA désactivé pour {current_user.email}",
        ip_address  = ip,
    )

    db.commit()

    return {
        "success": True,
        "data":    {},
        "message": "2FA désactivé. Votre compte est moins protégé.",
    }
