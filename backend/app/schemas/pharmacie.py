# ============================================================
# PharmaGeo CM — Schémas Pharmacie
# Fichier : backend/app/schemas/pharmacie.py
# Auteur  : Nathanael Ketsiam
# ============================================================
from __future__ import annotations
from typing import Optional
from pydantic import BaseModel, EmailStr, field_validator


class PharmacieResponse(BaseModel):
    id:                  int
    name:                str
    address:             Optional[str]
    latitude:            float
    longitude:           float
    phone:               Optional[str]
    whatsapp_number:     Optional[str]
    owner_user_id:       Optional[int]
    is_active:           bool
    verification_status: str
    verified_at:         Optional[str]
    reliability_score:   float
    report_count:        int
    created_at:          str

    model_config = {"from_attributes": True}


class PharmacieRegisterRequest(BaseModel):
    name:             str
    address:          str
    latitude:         float
    longitude:        float
    phone:            str
    whatsapp_number:  Optional[str] = None
    owner_email:      EmailStr
    owner_first_name: str
    owner_last_name:  str
    owner_password:   str
    licence_number:   Optional[str] = None

    @field_validator("name")
    @classmethod
    def name_not_empty(cls, v: str) -> str:
        if len(v.strip()) < 3:
            raise ValueError("Le nom doit contenir au moins 3 caractères.")
        return v.strip()

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        if not v.startswith("+237"):
            raise ValueError("Le numéro doit commencer par +237 (Cameroun).")
        return v

    @field_validator("latitude")
    @classmethod
    def validate_lat(cls, v: float) -> float:
        if not (1.6 <= v <= 13.1):
            raise ValueError("Latitude hors bornes Cameroun (1.6-13.1)")
        return v

    @field_validator("longitude")
    @classmethod
    def validate_lng(cls, v: float) -> float:
        if not (8.4 <= v <= 16.2):
            raise ValueError("Longitude hors bornes Cameroun (8.4-16.2)")
        return v

    @field_validator("owner_password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Le mot de passe doit contenir au moins 8 caractères.")
        return v
