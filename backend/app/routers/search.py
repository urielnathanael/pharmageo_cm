# ============================================================
# PharmaGeo CM — Router : Recherche médicaments
# Fichier    : backend/app/routers/search.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.1 | Avril 2026
# FIX v1.1   : Haversine SQL — text().label() → literal_column()
#              SQLAlchemy text() ne supporte pas .label() (NotImplementedError).
#              Solution : literal_column() qui hérite de ColumnElement et
#              implémente .label(), .asc(), les comparaisons (<=, >) etc.
# ============================================================

import math
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import and_, func, or_, text, literal_column
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.models import (
    Medication,
    Pharmacy,
    PharmacyStock,
    SearchLog,
    VerificationStatus,
)
from app.utils.rate_limiter import get_client_ip, get_optional_user
from app.models.models import User

router = APIRouter(prefix="/search", tags=["Search"])


# ════════════════════════════════════════════════════════════════════════════
# Schémas Pydantic
# ════════════════════════════════════════════════════════════════════════════

class MedicationResult(BaseModel):
    id: int
    name: str
    dci: Optional[str] = None
    category: Optional[str] = None


class PharmacyResult(BaseModel):
    id: int
    name: str
    address: Optional[str] = None
    city: Optional[str] = None
    quarter: Optional[str] = None
    latitude: float
    longitude: float
    phone: Optional[str] = None
    whatsapp: Optional[str] = None
    is_verified: bool
    reliability_score: float


class SearchResult(BaseModel):
    pharmacy: PharmacyResult
    medication: MedicationResult
    quantity: int
    price_fcfa: int
    distance_km: float
    walk_minutes: int
    moto_minutes: int
    updated_at: str
    freshness: str


class OutOfStockRedirect(BaseModel):
    pharmacy: PharmacyResult
    medication: MedicationResult
    quantity: int
    price_fcfa: int
    distance_km: float


class SearchResponse(BaseModel):
    success: bool = True
    data: dict
    message: str = "Recherche effectuée avec succès"
    total: int = 0
    query: str = ""
    lat: float = 0.0
    lng: float = 0.0
    radius_km: int = 5


# ════════════════════════════════════════════════════════════════════════════
# Helpers
# ════════════════════════════════════════════════════════════════════════════

def haversine_km(lat1, lng1, lat2, lng2):
    R = 6371.0
    lat1_r, lng1_r = math.radians(lat1), math.radians(lng1)
    lat2_r, lng2_r = math.radians(lat2), math.radians(lng2)
    dlat = lat2_r - lat1_r
    dlng = lng2_r - lng1_r
    a = math.sin(dlat/2)**2 + math.cos(lat1_r)*math.cos(lat2_r)*math.sin(dlng/2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def estimate_walk_minutes(distance_km):
    return max(1, int((distance_km / 5.0) * 60))


def estimate_moto_minutes(distance_km):
    return max(1, int((distance_km / 25.0) * 60))


def get_freshness_status(updated_at):
    now = datetime.now(timezone.utc)
    if updated_at.tzinfo is None:
        updated_at = updated_at.replace(tzinfo=timezone.utc)
    hours_old = (now - updated_at).total_seconds() / 3600
    if hours_old < 6:
        return "fresh"
    elif hours_old < 24:
        return "stale"
    elif hours_old < 72:
        return "old"
    return "unreliable"


def extract_city_from_address(address):
    if not address:
        return None
    cities = ["Yaoundé","Douala","Bafoussam","Garoua","Bamenda","Maroua",
              "Ngaoundéré","Kumba","Ebolowa","Bertoua","Loum","Kribi","Limbé","Edéa","Nkongsamba"]
    for city in cities:
        if city.lower() in address.lower():
            return city
    return None


def extract_quarter_from_address(address):
    if not address:
        return None
    parts = address.split(",")
    return parts[0].strip() if len(parts) > 1 else None


CAMEROON_BOUNDS = {"min_lat": 1.6, "max_lat": 13.1, "min_lng": 8.4, "max_lng": 16.2}


def _haversine_col(lat: float, lng: float):
    """
    FIX v1.1 — literal_column() vs text()
    text() → TextClause, pas de .label() → NotImplementedError
    literal_column() → ColumnClause → .label(), .asc(), <=, > supportés
    lat/lng sont des floats validés (CAMEROON_BOUNDS) → pas de risque injection
    LEAST(1.0, ...) évite ACOS hors domaine [-1,1] sur valeurs limites
    """
    expr = (
        f"(6371.0 * ACOS(LEAST(1.0,"
        f" COS(RADIANS({lat})) * COS(RADIANS(pharmacies.latitude))"
        f" * COS(RADIANS(pharmacies.longitude) - RADIANS({lng}))"
        f" + SIN(RADIANS({lat})) * SIN(RADIANS(pharmacies.latitude))"
        f")))"
    )
    return literal_column(expr)


# ════════════════════════════════════════════════════════════════════════════
# GET /search/suggestions — Autocomplete
# ════════════════════════════════════════════════════════════════════════════

@router.get("/suggestions", summary="Suggestions d'autocomplétion pour les médicaments")
async def get_search_suggestions(
    q:     str = Query(..., min_length=2),
    limit: int = Query(6, ge=1, le=20),
    db:    Session = Depends(get_db),
):
    """Retourne une liste de noms de médicaments correspondant au début de la saisie."""
    suggestions = (
        db.query(Medication.name)
        .filter(
            Medication.deleted_at.is_(None),
            Medication.name.ilike(f"{q}%")
        )
        .distinct()
        .limit(limit)
        .all()
    )
    
    return {
        "success": True,
        "data": {
            "suggestions": [s.name for s in suggestions]
        },
        "message": f"{len(suggestions)} suggestion(s)"
    }


# ════════════════════════════════════════════════════════════════════════════
# Endpoint Principal
# ════════════════════════════════════════════════════════════════════════════

@router.get("", summary="Rechercher un médicament dans les pharmacies proches")
async def search_medications(
    medication_query: str = Query(..., min_length=2, max_length=100),
    lat: float = Query(...),
    lng: float = Query(...),
    radius_km: int = Query(default=5, ge=1, le=50),
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    if not (CAMEROON_BOUNDS["min_lat"] <= lat <= CAMEROON_BOUNDS["max_lat"]):
        raise HTTPException(400, f"Latitude hors bornes Cameroun")
    if not (CAMEROON_BOUNDS["min_lng"] <= lng <= CAMEROON_BOUNDS["max_lng"]):
        raise HTTPException(400, f"Longitude hors bornes Cameroun")

    haversine = _haversine_col(lat, lng)
    distance_col = haversine.label("distance_km")

    # Recherche médicaments
    medications = db.query(Medication).filter(
        Medication.deleted_at.is_(None),
        Medication.controlled_substance == False,
        or_(
            Medication.name.ilike(f"%{medication_query}%"),
            Medication.dci.ilike(f"%{medication_query}%"),
            Medication.aliases.ilike(f"%{medication_query}%"),
        )
    ).limit(5).all()

    if not medications:
        words = medication_query.split()
        if len(words) > 1:
            conds = []
            for w in words:
                conds += [Medication.name.ilike(f"%{w}%"), Medication.dci.ilike(f"%{w}%")]
            medications = db.query(Medication).filter(
                Medication.deleted_at.is_(None),
                Medication.controlled_substance == False,
                or_(*conds)
            ).limit(5).all()

    if not medications:
        return SearchResponse(
            success=True, data={"results": [], "out_of_stock_redirects": []},
            message="Aucun médicament trouvé", total=0, query=medication_query,
            lat=lat, lng=lng, radius_km=radius_km,
        )

    medication_ids = [m.id for m in medications]

    # Stocks dans le rayon
    stock_results = (
        db.query(PharmacyStock, Pharmacy, Medication, distance_col)
        .join(Pharmacy, PharmacyStock.pharmacy_id == Pharmacy.id)
        .join(Medication, PharmacyStock.medication_id == Medication.id)
        .filter(
            PharmacyStock.deleted_at.is_(None),
            Pharmacy.deleted_at.is_(None),
            Pharmacy.is_active == True,
            Pharmacy.verification_status == VerificationStatus.VERIFIED,
            PharmacyStock.medication_id.in_(medication_ids),
            haversine <= radius_km,
        )
        .order_by(PharmacyStock.quantity.desc(), haversine.asc())
        .limit(limit)
    ).all()

    results = []
    for stock, pharmacy, medication, distance_km in stock_results:
        d = float(distance_km)
        results.append(SearchResult(
            pharmacy=PharmacyResult(
                id=pharmacy.id, name=pharmacy.name, address=pharmacy.address,
                city=extract_city_from_address(pharmacy.address),
                quarter=extract_quarter_from_address(pharmacy.address),
                latitude=float(pharmacy.latitude), longitude=float(pharmacy.longitude),
                phone=pharmacy.phone, whatsapp=pharmacy.whatsapp_number,
                is_verified=(pharmacy.verification_status == VerificationStatus.VERIFIED),
                reliability_score=float(pharmacy.reliability_score),
            ),
            medication=MedicationResult(
                id=medication.id, name=medication.name, dci=medication.dci, category=medication.category,
            ),
            quantity=stock.quantity, price_fcfa=stock.price_fcfa,
            distance_km=round(d, 2), walk_minutes=estimate_walk_minutes(d),
            moto_minutes=estimate_moto_minutes(d),
            updated_at=stock.updated_at.isoformat(),
            freshness=get_freshness_status(stock.updated_at),
        ))

    # Alternatives hors rayon si rupture totale
    redirects = []
    if not [r for r in results if r.quantity > 0]:
        redirect_results = (
            db.query(PharmacyStock, Pharmacy, Medication, distance_col)
            .join(Pharmacy, PharmacyStock.pharmacy_id == Pharmacy.id)
            .join(Medication, PharmacyStock.medication_id == Medication.id)
            .filter(
                PharmacyStock.deleted_at.is_(None),
                Pharmacy.deleted_at.is_(None),
                Pharmacy.is_active == True,
                Pharmacy.verification_status == VerificationStatus.VERIFIED,
                PharmacyStock.medication_id.in_(medication_ids),
                PharmacyStock.quantity > 0,
                haversine > radius_km,
            )
            .order_by(haversine.asc())
            .limit(5)
        ).all()

        for stock, pharmacy, medication, distance_km in redirect_results:
            d = float(distance_km)
            redirects.append(OutOfStockRedirect(
                pharmacy=PharmacyResult(
                    id=pharmacy.id, name=pharmacy.name, address=pharmacy.address,
                    city=extract_city_from_address(pharmacy.address),
                    quarter=extract_quarter_from_address(pharmacy.address),
                    latitude=float(pharmacy.latitude), longitude=float(pharmacy.longitude),
                    phone=pharmacy.phone, whatsapp=pharmacy.whatsapp_number,
                    is_verified=(pharmacy.verification_status == VerificationStatus.VERIFIED),
                    reliability_score=float(pharmacy.reliability_score),
                ),
                medication=MedicationResult(
                    id=medication.id, name=medication.name, dci=medication.dci, category=medication.category,
                ),
                quantity=stock.quantity, price_fcfa=stock.price_fcfa, distance_km=round(d, 2),
            ))

    # Log recherche
    try:
        db.add(SearchLog(
            user_id=current_user.id if current_user else None,
            medication_query=medication_query, latitude=lat, longitude=lng,
            results_count=len(results),
        ))
        db.commit()
    except Exception:
        db.rollback()

    msg = f"{len(results)} pharmacie(s) trouvée(s)"
    if redirects:
        msg += f" — {len(redirects)} alternative(s) hors rayon"

    return SearchResponse(
        success=True,
        data={"results": [r.model_dump() for r in results],
              "out_of_stock_redirects": [r.model_dump() for r in redirects]},
        message=msg, total=len(results), query=medication_query,
        lat=lat, lng=lng, radius_km=radius_km,
    )
