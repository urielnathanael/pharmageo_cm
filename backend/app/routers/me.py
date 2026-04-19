# ============================================================
# PharmaGeo CM — Router : /users/me
# Fichier    : backend/app/routers/me.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Description: Alias /users/me pour le frontend Angular.
#              Le frontend appelle /users/me, /users/me/change-password,
#              /users/me/connection-logs — ce router les expose proprement.
# Préfixe    : /users/me
# ============================================================

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from passlib.context import CryptContext
from pydantic import BaseModel, field_validator
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.models import ConnectionLog, User
from app.services import audit_service, connection_log_service
from app.utils.rate_limiter import get_current_user

router  = APIRouter(prefix="/users/me", tags=["Mon profil"])
pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ════════════════════════════════════════════════════════════════════════════
# GET /users/me — profil de l'utilisateur connecté
# ════════════════════════════════════════════════════════════════════════════

@router.get("", summary="Mon profil utilisateur")
async def get_my_profile(
    current_user: User    = Depends(get_current_user),
):
    """
    Retourne le profil complet de l'utilisateur connecté.
    Alias de GET /profile/me — exposé ici car le frontend Angular
    appelle systématiquement /users/me.
    """
    return {
        "success": True,
        "data": {
            "id":           current_user.id,
            "email":        current_user.email,
            "first_name":   current_user.first_name,
            "last_name":    current_user.last_name,
            "phone":        current_user.phone,
            "role":         current_user.role.value,
            "is_active":    current_user.is_active,
            "is_verified":  current_user.is_verified,
            "avatar_url":   current_user.avatar_url,
            "login_count":  current_user.login_count,
            "last_login_at": current_user.last_login_at.isoformat() if current_user.last_login_at else None,
            "created_at":   current_user.created_at.isoformat(),
        },
        "message": "Profil chargé",
    }


# ════════════════════════════════════════════════════════════════════════════
# PUT /users/me — mise à jour du profil
# ════════════════════════════════════════════════════════════════════════════

class ProfileUpdateRequest(BaseModel):
    first_name: Optional[str] = None
    last_name:  Optional[str] = None
    phone:      Optional[str] = None
    avatar_url: Optional[str] = None


@router.put("", summary="Mettre à jour mon profil")
async def update_my_profile(
    body:         ProfileUpdateRequest,
    db:           Session = Depends(get_db),
    current_user: User    = Depends(get_current_user),
):
    if body.first_name: current_user.first_name = body.first_name
    if body.last_name:  current_user.last_name  = body.last_name
    if body.phone:      current_user.phone       = body.phone
    if body.avatar_url: current_user.avatar_url  = body.avatar_url
    current_user.updated_at = datetime.now(timezone.utc)
    db.commit()
    return {"success": True, "data": {}, "message": "Profil mis à jour."}


# ════════════════════════════════════════════════════════════════════════════
# POST /users/me/change-password
# ════════════════════════════════════════════════════════════════════════════

class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password:     str

    @field_validator("new_password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Le nouveau mot de passe doit contenir au moins 8 caractères.")
        return v


@router.post("/change-password", summary="Changer mon mot de passe")
async def change_password(
    body:         ChangePasswordRequest,
    db:           Session = Depends(get_db),
    current_user: User    = Depends(get_current_user),
):
    """
    Permet à un utilisateur connecté de changer son mot de passe.
    Vérifie l'ancien mot de passe avant tout changement.
    Révoque tous les refresh tokens existants (sécurité).
    """
    if not pwd_ctx.verify(body.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=400,
            detail="Le mot de passe actuel est incorrect.",
        )

    current_user.password_hash = pwd_ctx.hash(body.new_password)
    current_user.updated_at    = datetime.now(timezone.utc)

    # Révoquer tous les refresh tokens (forcer reconnexion sur autres appareils)
    from app.models.models import RefreshToken
    db.query(RefreshToken).filter(
        RefreshToken.user_id    == current_user.id,
        RefreshToken.is_revoked == False,  # noqa: E712
    ).update({"is_revoked": True})

    audit_service.log_action(
        db=db, user=current_user, action="PASSWORD_CHANGE",
        table_name="users", record_id=current_user.id,
        description=f"Changement de mot de passe par {current_user.email}",
    )
    db.commit()
    return {
        "success": True,
        "data":    {},
        "message": "Mot de passe modifié. Veuillez vous reconnecter sur vos autres appareils.",
    }


# ════════════════════════════════════════════════════════════════════════════
# GET /users/me/connection-logs — historique de connexion personnel
# ════════════════════════════════════════════════════════════════════════════

@router.get("/connection-logs", summary="Mon historique de connexion")
async def get_my_connection_logs(
    page:  int     = Query(1, ge=1),
    limit: int     = Query(20, ge=1, le=100),
    db:    Session = Depends(get_db),
    actor: User    = Depends(get_current_user),
):
    """
    Retourne les 90 derniers jours d'historique de connexion
    de l'utilisateur connecté — données personnelles uniquement.
    """
    since_90d = datetime.now(timezone.utc) - timedelta(days=90)

    query = db.query(ConnectionLog).filter(
        ConnectionLog.user_id    == actor.id,
        ConnectionLog.created_at >= since_90d,
    )
    total = query.count()
    logs  = (
        query
        .order_by(ConnectionLog.created_at.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    return {
        "success": True,
        "data": [
            {
                "id":             l.id,
                "event_type":     l.event_type.value,
                "ip_address":     l.ip_address,
                "device_type":    l.device_type,
                "location_city":  l.location_city,
                "failure_reason": l.failure_reason,
                "created_at":     l.created_at.isoformat(),
            }
            for l in logs
        ],
        "total": total,
        "page":  page,
        "pages": max(1, -(-total // limit)),
        "message": "Historique limité aux 90 derniers jours.",
    }
