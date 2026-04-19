# ============================================================
# PharmaGeo CM — Router : Vérification email
# Fichier    : backend/app/routers/verify_email.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Description:
#   GET  /auth/verify-email   → Confirmer l'email via le token du lien
#   POST /auth/resend-verification → Renvoyer le lien de confirmation
# ============================================================

from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, field_validator
from sqlalchemy.orm import Session
import re

from app.core.config import settings
from app.core.database import get_db
from app.models.models import User
from app.services import audit_service
from app.services.notification_service import get_notification_sender
from app.utils.rate_limiter import get_client_ip, get_current_user

router = APIRouter(prefix="/auth", tags=["Auth"])


class ResendVerificationRequest(BaseModel):
    email: str

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        if not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', v):
            raise ValueError("Email invalide")
        return v.lower()


# ════════════════════════════════════════════════════════════════════════════
# GET /auth/verify-email?token=XXX — Confirmer l'email
# ════════════════════════════════════════════════════════════════════════════

@router.get("/verify-email", summary="Confirmer l'adresse email via le lien")
async def verify_email(
    token:   str,
    request: Request,
    db:      Session = Depends(get_db),
):
    """
    Confirme l'email d'un utilisateur via le token reçu par email.
    - Token valide 24h
    - Si expiré → proposer de renvoyer le lien
    - Si déjà vérifié → retourner succès silencieux
    """
    ip = get_client_ip(request)

    user = db.query(User).filter(
        User.email_verification_token == token,
        User.deleted_at               == None,   # noqa: E711
    ).first()

    if not user:
        raise HTTPException(
            status_code = status.HTTP_400_BAD_REQUEST,
            detail      = "Lien de vérification invalide ou déjà utilisé.",
        )

    # Déjà vérifié → succès silencieux
    if user.is_verified:
        return {
            "success": True,
            "data":    {},
            "message": "Email déjà confirmé. Vous pouvez vous connecter.",
        }

    # Vérifier l'expiration
    if user.email_verification_expires:
        exp = user.email_verification_expires
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        if datetime.now(timezone.utc) > exp:
            raise HTTPException(
                status_code = status.HTTP_400_BAD_REQUEST,
                detail      = (
                    "Ce lien a expiré (validité 24h). "
                    "Utilisez POST /auth/resend-verification pour en recevoir un nouveau."
                ),
            )

    # Activer la vérification
    user.is_verified                  = True
    user.email_verification_token     = None
    user.email_verification_expires   = None
    user.updated_at                   = datetime.now(timezone.utc)

    audit_service.log_action(
        db          = db,
        user        = user,
        action      = "EMAIL_VERIFIED",
        table_name  = "users",
        record_id   = user.id,
        description = f"Email {user.email} confirmé depuis {ip}",
        ip_address  = ip,
    )

    db.commit()

    return {
        "success": True,
        "data":    {"email": user.email},
        "message": "Email confirmé avec succès. Vous pouvez maintenant vous connecter.",
    }


# ════════════════════════════════════════════════════════════════════════════
# POST /auth/resend-verification — Renvoyer le lien de confirmation
# Rate limit : 3/heure par email pour éviter les abus
# ════════════════════════════════════════════════════════════════════════════

@router.post("/resend-verification", summary="Renvoyer le lien de confirmation email")
async def resend_verification(
    body:    ResendVerificationRequest,
    request: Request,
    db:      Session = Depends(get_db),
):
    """
    Renvoie un nouveau lien de confirmation email.
    Réponse identique que l'email existe ou non (anti-énumération).
    """
    ip = get_client_ip(request)

    user = db.query(User).filter(
        User.email      == body.email,
        User.deleted_at == None,   # noqa: E711
    ).first()

    if user and not user.is_verified:
        # Générer un nouveau token
        new_token = secrets.token_urlsafe(32)
        user.email_verification_token   = new_token
        user.email_verification_expires = (
            datetime.now(timezone.utc) + timedelta(hours=24)
        )

        verify_url = f"{settings.FRONTEND_URL}/verify-email?token={new_token}"
        get_notification_sender().send(
            recipient = user.email,
            message   = (
                f"PharmaGeo CM — Nouveau lien de confirmation : {verify_url} "
                f"(valide 24h)"
            ),
        )

        audit_service.log_action(
            db          = db,
            user        = user,
            action      = "EMAIL_VERIFICATION_RESENT",
            table_name  = "users",
            record_id   = user.id,
            description = f"Renvoi lien confirmation email pour {user.email}",
            ip_address  = ip,
        )

        db.commit()

    # Réponse identique (anti-énumération)
    return {
        "success": True,
        "data":    {},
        "message": "Si cet email est enregistré et non confirmé, un nouveau lien a été envoyé.",
    }
