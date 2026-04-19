# ============================================================
# PharmaGeo CM — Router : Traffic & Directions
# Fichier    : backend/app/routers/traffic.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Description: Calcul d'itinéraires avec info trafic (Google Maps API)
# ============================================================


from typing import Optional

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from app.core.config import settings

router = APIRouter(prefix="/traffic", tags=["Traffic & Directions"])


# ════════════════════════════════════════════════════════════════════════════
# Schémas Pydantic
# ════════════════════════════════════════════════════════════════════════════

class RouteRequest(BaseModel):
    """Requête de calcul d'itinéraire."""
    origin_lat: float
    origin_lng: float
    dest_lat: float
    dest_lng: float
    departure_time: Optional[str] = None  # "now" ou timestamp ISO


class TrafficCondition(BaseModel):
    """Condition de trafic sur un segment."""
    segment: str
    duration_seconds: int
    duration_in_traffic_seconds: int
    traffic_level: str  # fast, typical, slow, very_slow
    color: str  # green, orange, red, dark_red


class RouteInfo(BaseModel):
    """Information complète sur l'itinéraire."""
    distance_meters: int
    distance_km: float
    duration_seconds: int
    duration_minutes: int
    duration_in_traffic_seconds: int
    duration_in_traffic_minutes: int
    traffic_delay_seconds: int
    traffic_delay_minutes: int
    traffic_level: str  # light, moderate, heavy, severe
    summary: str
    steps: list[dict] = []
    warnings: list[str] = []
    has_traffic_data: bool


class RouteResponse(BaseModel):
    """Réponse de calcul d'itinéraire."""
    success: bool
    data: Optional[RouteInfo] = None
    message: str = ""
    fallback: bool = False  # True si on a utilisé Haversine (pas de Google Maps)


# ════════════════════════════════════════════════════════════════════════════
# Helpers
# ════════════════════════════════════════════════════════════════════════════

def classify_traffic_level(traffic_delay_ratio: float) -> str:
    """
    Classifie le niveau de trafic basé sur le ratio delay/duration.
    
    traffic_delay_ratio = (duration_in_traffic - duration) / duration
    """
    if traffic_delay_ratio < 0.1:
        return "light"       # < 10% de délai
    elif traffic_delay_ratio < 0.3:
        return "moderate"    # 10-30% de délai
    elif traffic_delay_ratio < 0.6:
        return "heavy"       # 30-60% de délai
    else:
        return "severe"      # > 60% de délai


def get_traffic_color(traffic_level: str) -> str:
    """Retourne la couleur associée au niveau de trafic."""
    colors = {
        "light": "green",
        "moderate": "orange",
        "heavy": "red",
        "severe": "dark_red"
    }
    return colors.get(traffic_level, "green")


def estimate_traffic_from_time(hour: int) -> str:
    """
    Estime le trafic basé sur l'heure (fallback sans Google Maps).
    Basé sur les patterns de trafic à Yaoundé/Douala.
    """
    # Heures de pointe au Cameroun
    morning_rush = (7 <= hour <= 9)
    evening_rush = (17 <= hour <= 19)
    lunch_rush = (12 <= hour <= 13)
    
    if morning_rush or evening_rush:
        return "heavy"
    elif lunch_rush:
        return "moderate"
    elif 10 <= hour <= 16:
        return "light"
    else:  # 20h - 6h
        return "light"


# ════════════════════════════════════════════════════════════════════════════
# Endpoint principal
# ════════════════════════════════════════════════════════════════════════════

@router.get("/route", summary="Calculer itinéraire avec trafic")
async def get_route_with_traffic(
    origin_lat: float = Query(..., description="Latitude point de départ"),
    origin_lng: float = Query(..., description="Longitude point de départ"),
    dest_lat: float = Query(..., description="Latitude destination"),
    dest_lng: float = Query(..., description="Longitude destination"),
    mode: str = Query(default="driving", description="Mode: driving, walking, bicycling"),
    departure_time: str = Query(default="now", description="'now' ou timestamp Unix"),
):
    """
    Calcule un itinéraire avec information trafic en temps réel.
    
    Si Google Maps API key est configuré → utilise Directions API avec traffic model
    Sinon → utilise estimation basée sur l'heure (fallback)
    
    Modes supportés:
    - driving: Voiture/moto (avec trafic)
    - walking: Marche (pas de trafic)
    - bicycling: Vélo (pas de trafic)
    """
    
    # Si pas de clé API → utiliser fallback
    if not settings.GOOGLE_MAPS_API_KEY:
        return await _calculate_route_fallback(
            origin_lat, origin_lng, dest_lat, dest_lng, mode
        )
    
    # Appel Google Maps Directions API
    try:
        return await _calculate_route_google(
            origin_lat, origin_lng, dest_lat, dest_lng, mode, departure_time
        )
    except Exception as e:
        # Si erreur Google → fallback
        return await _calculate_route_fallback(
            origin_lat, origin_lng, dest_lat, dest_lng, mode
        )


async def _calculate_route_google(
    origin_lat: float,
    origin_lng: float,
    dest_lat: float,
    dest_lng: float,
    mode: str,
    departure_time: str,
) -> RouteResponse:
    """Calcule l'itinéraire via Google Maps Directions API."""
    
    origin = f"{origin_lat},{origin_lng}"
    destination = f"{dest_lat},{dest_lng}"
    
    params = {
        "origin": origin,
        "destination": destination,
        "mode": mode,
        "key": settings.GOOGLE_MAPS_API_KEY,
        "units": "metric",
        "language": "fr",
    }
    
    # Ajouter traffic model pour mode driving
    if mode == "driving":
        params["departure_time"] = departure_time
        params["traffic_model"] = "best_guess"  # best_guess, optimistic, pessimistic
    
    url = "https://maps.googleapis.com/maps/api/directions/json"
    
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(url, params=params)
        response.raise_for_status()
        data = response.json()
    
    if data["status"] != "OK":
        raise HTTPException(
            status_code=500,
            detail=f"Google Maps API error: {data['status']}",
        )
    
    if not data.get("routes"):
        return RouteResponse(
            success=False,
            message="Aucun itinéraire trouvé",
        )
    
    route = data["routes"][0]
    leg = route["legs"][0]
    
    # Extraire données
    distance_m = leg["distance"]["value"]
    distance_km = distance_m / 1000.0
    
    duration_s = leg["duration"]["value"]
    duration_min = round(duration_s / 60)
    
    # Duration avec trafic (si disponible)
    if "duration_in_traffic" in leg:
        duration_traffic_s = leg["duration_in_traffic"]["value"]
        duration_traffic_min = round(duration_traffic_s / 60)
        has_traffic = True
    else:
        duration_traffic_s = duration_s
        duration_traffic_min = duration_min
        has_traffic = False
    
    # Calculer délai trafic
    delay_s = duration_traffic_s - duration_s
    delay_min = round(delay_s / 60)
    delay_ratio = delay_s / duration_s if duration_s > 0 else 0
    
    traffic_level = classify_traffic_level(delay_ratio)
    
    # Extraire étapes
    steps = []
    for step in leg.get("steps", []):
        steps.append({
            "instruction": step.get("html_instructions", ""),
            "distance_m": step["distance"]["value"],
            "duration_s": step["duration"]["value"],
        })
    
    # Warnings
    warnings = leg.get("warnings", [])
    
    route_info = RouteInfo(
        distance_meters=distance_m,
        distance_km=round(distance_km, 2),
        duration_seconds=duration_s,
        duration_minutes=duration_min,
        duration_in_traffic_seconds=duration_traffic_s,
        duration_in_traffic_minutes=duration_traffic_min,
        traffic_delay_seconds=delay_s,
        traffic_delay_minutes=delay_min,
        traffic_level=traffic_level,
        summary=route.get("summary", ""),
        steps=steps[:10],  # Limiter à 10 étapes
        warnings=warnings,
        has_traffic_data=has_traffic,
    )
    
    message = f"{distance_km:.1f} km — {duration_traffic_min} min"
    if has_traffic and delay_s > 0:
        message += f" (+{delay_min} min de trafic)"
    
    return RouteResponse(
        success=True,
        data=route_info,
        message=message,
    )


async def _calculate_route_fallback(
    origin_lat: float,
    origin_lng: float,
    dest_lat: float,
    dest_lng: float,
    mode: str,
) -> RouteResponse:
    """
    Fallback sans Google Maps API.
    Utilise Haversine + estimation basée sur l'heure.
    """
    import math
    
    # Haversine distance
    R = 6371.0
    lat1, lng1 = math.radians(origin_lat), math.radians(origin_lng)
    lat2, lng2 = math.radians(dest_lat), math.radians(dest_lng)
    
    dlat = lat2 - lat1
    dlng = lng2 - lng1
    
    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlng/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    
    distance_km = R * c
    
    # Vitesse moyenne selon mode
    if mode == "walking":
        speed_kmh = 5
        traffic_factor = 1.0  # Pas de trafic pour marche
    elif mode == "bicycling":
        speed_kmh = 15
        traffic_factor = 1.0
    else:  # driving
        speed_kmh = 25  # Moyenne en ville
        # Estimer trafic basé sur l'heure
        from datetime import datetime
        current_hour = datetime.now().hour
        traffic_level = estimate_traffic_from_time(current_hour)
        
        if traffic_level == "light":
            traffic_factor = 1.1
        elif traffic_level == "moderate":
            traffic_factor = 1.3
        elif traffic_level == "heavy":
            traffic_factor = 1.6
        else:  # severe
            traffic_factor = 2.0
    
    duration_hours = distance_km / speed_kmh
    duration_minutes = round(duration_hours * 60)
    duration_seconds = duration_minutes * 60
    
    # Avec trafic
    duration_traffic_minutes = round(duration_minutes * traffic_factor)
    duration_traffic_seconds = duration_traffic_minutes * 60
    
    delay_minutes = duration_traffic_minutes - duration_minutes
    delay_seconds = delay_minutes * 60
    
    delay_ratio = delay_seconds / duration_seconds if duration_seconds > 0 else 0
    traffic_level = classify_traffic_level(delay_ratio)
    
    route_info = RouteInfo(
        distance_meters=round(distance_km * 1000),
        distance_km=round(distance_km, 2),
        duration_seconds=duration_seconds,
        duration_minutes=duration_minutes,
        duration_in_traffic_seconds=duration_traffic_seconds,
        duration_in_traffic_minutes=duration_traffic_minutes,
        traffic_delay_seconds=delay_seconds,
        traffic_delay_minutes=delay_minutes,
        traffic_level=traffic_level,
        summary="Estimation (fallback sans Google Maps)",
        steps=[],
        warnings=["Google Maps API non configuré — utilisation d'estimations"],
        has_traffic_data=False,
    )
    
    message = f"{distance_km:.1f} km — ~{duration_traffic_minutes} min (estimé)"
    
    return RouteResponse(
        success=True,
        data=route_info,
        message=message,
        fallback=True,
    )


# ════════════════════════════════════════════════════════════════════════════
# Endpoint: État du trafic pour une zone
# ════════════════════════════════════════════════════════════════════════════

@router.get("/status", summary="État du trafic pour une zone")
async def get_traffic_status(
    lat: float = Query(..., description="Latitude centre zone"),
    lng: float = Query(..., description="Longitude centre zone"),
    radius_km: float = Query(default=5, description="Rayon en km"),
):
    """
    Retourne une estimation de l'état du trafic dans une zone.
    
    Sans Google Maps → utilise modèle basé sur l'heure.
    Avec Google Maps → pourrait utiliser Roads API (à implémenter).
    """
    from datetime import datetime
    
    current_hour = datetime.now().hour
    traffic_level = estimate_traffic_from_time(current_hour)
    
    # Description contextuelle
    descriptions = {
        "light": "Trafic fluide — Temps de circulation normal",
        "moderate": "Trafic modéré — Quelques ralentissements",
        "heavy": "Trafic dense — Ralentissements importants attendus",
        "severe": "Trafic très dense — Embouteillages probables"
    }
    
    # Conseils
    tips = {
        "light": "Bon moment pour se déplacer",
        "moderate": "Prévoir un peu de temps supplémentaire",
        "heavy": "Envisager un itinéraire alternatif ou moto-taxi",
        "severe": "Fort trafic attendu — Décaler si possible"
    }
    
    return {
        "success": True,
        "data": {
            "location": {
                "lat": lat,
                "lng": lng,
                "radius_km": radius_km,
            },
            "current_hour": current_hour,
            "traffic_level": traffic_level,
            "description": descriptions[traffic_level],
            "tip": tips[traffic_level],
            "color": get_traffic_color(traffic_level),
        },
        "message": f"Trafic {traffic_level} dans la zone",
        "note": "Estimation basée sur l'heure. Google Maps API non configuré.",
    }
