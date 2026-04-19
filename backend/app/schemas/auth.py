# ============================================================
# PharmaGeo CM — Pydantic Schemas : Auth
# Fichier    : backend/app/schemas/auth.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# ============================================================

from __future__ import annotations

import re
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator


# ════════════════════════════════════════════════════════════════════════════
# Helpers de validation
# ════════════════════════════════════════════════════════════════════════════

_PASSWORD_REGEX = re.compile(
    r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[^a-zA-Z\d\s]).{8,128}$"
)
_PHONE_REGEX = re.compile(r"^\+?[1-9]\d{7,14}$")


# ════════════════════════════════════════════════════════════════════════════
# Sous-schémas réutilisables
# ════════════════════════════════════════════════════════════════════════════

class UserPublicSchema(BaseModel):
    """Profil utilisateur renvoyé après authentification — sans données sensibles."""
    id:           int
    email:        str
    first_name:   str
    last_name:    str
    full_name:    str
    role:         str
    is_active:    bool
    is_verified:  bool
    avatar_url:   Optional[str]
    phone:        Optional[str]
    login_count:  int
    last_login_at: Optional[datetime]
    two_fa_enabled: bool
    accepted_terms_at: Optional[datetime]
    created_at:   datetime

    model_config = {"from_attributes": True}


# ════════════════════════════════════════════════════════════════════════════
# LOGIN
# ════════════════════════════════════════════════════════════════════════════

class LoginRequest(BaseModel):
    """Corps de la requête POST /api/v1/auth/login."""
    email:       EmailStr = Field(..., description="Adresse email de l'utilisateur")
    password:    str      = Field(..., min_length=1, max_length=128, description="Mot de passe")
    remember_me: bool     = Field(default=False, description="Session longue durée (30j vs 1j)")

    @field_validator("email")
    @classmethod
    def email_lowercase(cls, v: str) -> str:
        return v.strip().lower()


class LoginSuccessData(BaseModel):
    """Payload `data` en cas de login réussi."""
    access_token:  str
    refresh_token: str
    token_type:    str = "bearer"
    expires_in:    int             # secondes
    user:          UserPublicSchema


class TwoFARequiredData(BaseModel):
    """Payload `data` quand 2FA est activé."""
    step:       str = "2fa_required"
    two_fa_token: str   # token temporaire signé (5 min) pour confirmer le TOTP
    message:    str = "Code TOTP requis"


# ════════════════════════════════════════════════════════════════════════════
# REGISTER — PATIENT
# ════════════════════════════════════════════════════════════════════════════

class RegisterPatientRequest(BaseModel):
    """Corps de la requête POST /api/v1/auth/register/patient."""
    email:        EmailStr = Field(..., description="Adresse email unique")
    password:     str      = Field(..., min_length=8, max_length=128)
    first_name:   str      = Field(..., min_length=1, max_length=100, description="Prénom")
    last_name:    str      = Field(..., min_length=1, max_length=100, description="Nom de famille")
    phone:        Optional[str] = Field(default=None, max_length=20)
    accept_terms: bool     = Field(..., description="Doit être true")

    @field_validator("email")
    @classmethod
    def email_lowercase(cls, v: str) -> str:
        return v.strip().lower()

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not _PASSWORD_REGEX.match(v):
            raise ValueError(
                "Le mot de passe doit contenir au moins 8 caractères, "
                "une majuscule, une minuscule, un chiffre et un caractère spécial."
            )
        return v

    @field_validator("first_name", "last_name")
    @classmethod
    def name_clean(cls, v: str) -> str:
        return v.strip()

    @field_validator("phone")
    @classmethod
    def phone_format(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        cleaned = v.strip()
        if not _PHONE_REGEX.match(cleaned):
            raise ValueError("Numéro de téléphone invalide (ex: +237612345678)")
        return cleaned

    @model_validator(mode="after")
    def must_accept_terms(self) -> "RegisterPatientRequest":
        if not self.accept_terms:
            raise ValueError("Vous devez accepter les conditions d'utilisation.")
        return self


class RegisterPatientData(BaseModel):
    """Payload `data` après inscription patient."""
    user:    UserPublicSchema
    message: str = "Vérifiez votre email pour activer votre compte."


# ════════════════════════════════════════════════════════════════════════════
# REGISTER — PHARMACIEN
# ════════════════════════════════════════════════════════════════════════════

class RegisterPharmacienRequest(BaseModel):
    """Corps de la requête POST /api/v1/auth/register/pharmacien."""
    # Compte utilisateur
    email:        EmailStr = Field(..., description="Email professionnel")
    password:     str      = Field(..., min_length=8, max_length=128)
    first_name:   str      = Field(..., min_length=1, max_length=100)
    last_name:    str      = Field(..., min_length=1, max_length=100)
    phone:        str      = Field(..., min_length=8, max_length=20, description="Obligatoire pour pharmacien")
    accept_terms: bool     = Field(...)

    # Pharmacie
    pharmacy_name:    str            = Field(..., min_length=2, max_length=255)
    pharmacy_address: Optional[str]  = Field(default=None, max_length=500)
    pharmacy_lat:     float          = Field(..., ge=-90,  le=90,  description="Latitude WGS84")
    pharmacy_lng:     float          = Field(..., ge=-180, le=180, description="Longitude WGS84")
    pharmacy_phone:   Optional[str]  = Field(default=None, max_length=20)
    whatsapp_number:  Optional[str]  = Field(default=None, max_length=20)

    @field_validator("email")
    @classmethod
    def email_lowercase(cls, v: str) -> str:
        return v.strip().lower()

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not _PASSWORD_REGEX.match(v):
            raise ValueError(
                "Mot de passe trop faible (8+ chars, maj, min, chiffre, spécial requis)."
            )
        return v

    @field_validator("first_name", "last_name", "pharmacy_name")
    @classmethod
    def strip_str(cls, v: str) -> str:
        return v.strip()

    @model_validator(mode="after")
    def must_accept_terms(self) -> "RegisterPharmacienRequest":
        if not self.accept_terms:
            raise ValueError("Vous devez accepter les conditions d'utilisation.")
        return self


class PharmacyPublicSchema(BaseModel):
    """Résumé pharmacie renvoyé après inscription pharmacien."""
    id:                  int
    name:                str
    latitude:            float
    longitude:           float
    verification_status: str

    model_config = {"from_attributes": True}


class RegisterPharmacienData(BaseModel):
    """Payload `data` après inscription pharmacien."""
    user:     UserPublicSchema
    pharmacy: PharmacyPublicSchema
    message:  str = "Compte créé. Votre pharmacie est en attente de vérification admin."


# ════════════════════════════════════════════════════════════════════════════
# REFRESH TOKEN
# ════════════════════════════════════════════════════════════════════════════

class RefreshTokenRequest(BaseModel):
    """Corps de la requête POST /api/v1/auth/refresh."""
    refresh_token: str = Field(..., min_length=10, description="JWT refresh token")


class RefreshTokenData(BaseModel):
    """Payload `data` après refresh réussi."""
    access_token: str
    token_type:   str = "bearer"
    expires_in:   int


# ════════════════════════════════════════════════════════════════════════════
# LOGOUT
# ════════════════════════════════════════════════════════════════════════════

class LogoutRequest(BaseModel):
    """Corps optionnel de la requête POST /api/v1/auth/logout."""
    refresh_token:    Optional[str] = Field(default=None, description="Révoque uniquement ce token")
    logout_all:       bool          = Field(default=False, description="Révoque TOUS les refresh tokens de cet utilisateur")


# ════════════════════════════════════════════════════════════════════════════
# VÉRIFICATION EMAIL
# ════════════════════════════════════════════════════════════════════════════

class VerifyEmailRequest(BaseModel):
    """Corps de la requête POST /api/v1/auth/verify-email."""
    token: str = Field(..., min_length=10, description="Token de vérification email")


# ════════════════════════════════════════════════════════════════════════════
# Réponse générique API (format uniforme)
# ════════════════════════════════════════════════════════════════════════════

class ApiResponse(BaseModel):
    """Format de réponse universel : { success, data, message }."""
    success: bool
    data:    Optional[object] = None
    message: str
