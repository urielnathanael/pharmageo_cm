# ============================================================
# PharmaGeo CM — Schémas Search
# Fichier : backend/app/schemas/search.py
# Auteur  : Nathanael Ketsiam
# ============================================================
from __future__ import annotations
from typing import Optional
from pydantic import BaseModel


class PharmacieInSearch(BaseModel):
    id:                int
    name:              str
    address:           Optional[str]
    city:              Optional[str]
    quarter:           Optional[str]
    latitude:          float
    longitude:         float
    phone:             Optional[str]
    whatsapp:          Optional[str]
    is_verified:       bool
    reliability_score: float


class MedicamentInSearch(BaseModel):
    id:       int
    name:     str
    dci:      Optional[str]
    category: Optional[str]


class SearchResult(BaseModel):
    pharmacie:    PharmacieInSearch
    medicament:   MedicamentInSearch
    quantity:     int
    price_fcfa:   int
    distance_km:  float
    walk_minutes: int
    moto_minutes: int
    updated_at:   str
    freshness:    str   # fresh | stale | old | unreliable


class OutOfStockRedirect(BaseModel):
    pharmacie:   PharmacieInSearch
    medicament:  MedicamentInSearch
    quantity:    int
    price_fcfa:  int
    distance_km: float


class SearchResponse(BaseModel):
    success:              bool  = True
    data:                 dict
    message:              str   = ""
    total:                int   = 0
    query:                str   = ""
    lat:                  float = 0.0
    lng:                  float = 0.0
    radius_km:            int   = 5
