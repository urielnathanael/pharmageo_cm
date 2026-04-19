# ============================================================
# PharmaGeo CM — Router : profil utilisateur
# Fichier    : backend/app/routers/profile.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Description: Endpoints profil connecté + enregistrement token push
# ============================================================
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.models import User
from app.utils.rate_limiter import get_current_user
from typing import Optional

router = APIRouter(prefix="/profile", tags=["Profile"])


class PushTokenRequest(BaseModel):
    device_push_token: str


class ProfileUpdateRequest(BaseModel):
    first_name: Optional[str] = None
    last_name:  Optional[str] = None
    phone:      Optional[str] = None
    avatar_url: Optional[str] = None


# ── GET /profile/me ───────────────────────────────────────────────────────
@router.get("/me", summary="Mon profil")
async def get_my_profile(
    current_user: User    = Depends(get_current_user),
):
    return {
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
        "last_login_at":current_user.last_login_at,
        "created_at":   current_user.created_at,
    }


# ── PUT /profile/push-token ───────────────────────────────────────────────
@router.put("/push-token", summary="Enregistrer token push Capacitor")
async def register_push_token(
    body:         PushTokenRequest,
    db:           Session = Depends(get_db),
    current_user: User    = Depends(get_current_user),
):
    """
    Enregistre le device token Firebase/Capacitor pour les notifications push.
    Appelé automatiquement par PushNotificationService au démarrage de l'app mobile.
    """
    current_user.device_push_token = body.device_push_token
    current_user.updated_at        = datetime.now(timezone.utc)
    db.commit()
    return {"message": "Token push enregistré avec succès."}


# ── PUT /profile/me ───────────────────────────────────────────────────────
@router.put("/me", summary="Mettre à jour mon profil")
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
    return {"message": "Profil mis à jour."}
