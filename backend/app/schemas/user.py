# ============================================================
# PharmaGeo CM — Schémas User
# Fichier : backend/app/schemas/user.py
# Auteur  : Nathanael Ketsiam
# ============================================================
from __future__ import annotations
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, field_validator
from app.models.models import UserRole


class UserResponse(BaseModel):
    id:               int
    email:            str
    first_name:       str
    last_name:        str
    phone:            Optional[str]
    role:             str
    is_active:        bool
    is_blacklisted:   bool
    is_verified:      bool
    blacklist_reason: Optional[str]
    last_login_at:    Optional[datetime]
    login_count:      int
    created_at:       datetime

    model_config = {"from_attributes": True}


class UserCreateRequest(BaseModel):
    email:      EmailStr
    password:   str
    first_name: str
    last_name:  str
    phone:      Optional[str] = None
    role:       UserRole      = UserRole.PATIENT

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Le mot de passe doit contenir au moins 8 caractères.")
        return v


class UserUpdateRequest(BaseModel):
    first_name: Optional[str] = None
    last_name:  Optional[str] = None
    phone:      Optional[str] = None
    avatar_url: Optional[str] = None
