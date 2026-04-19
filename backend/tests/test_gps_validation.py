# ============================================================
# PharmaGeo CM — Tests validation GPS (bornes Cameroun)
# Fichier    : backend/tests/test_gps_validation.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# ============================================================

from __future__ import annotations
import pytest


# ════════════════════════════════════════════════════════════════════════════
# Bornes GPS Cameroun
# ════════════════════════════════════════════════════════════════════════════
LAT_MIN, LAT_MAX = 1.6,  13.1
LNG_MIN, LNG_MAX = 8.4,  16.2


def _validate_coords(lat: float | str, lng: float | str) -> tuple[bool, str]:
    """
    Simule la validation côté serveur des coordonnées GPS.
    Retourne (valid: bool, error: str).
    """
    try:
        lat_f = float(lat)
        lng_f = float(lng)
    except (TypeError, ValueError):
        return False, "Les coordonnées doivent être des nombres."

    if not (LAT_MIN <= lat_f <= LAT_MAX):
        return False, f"Latitude hors des bornes du Cameroun ({LAT_MIN}–{LAT_MAX})."
    if not (LNG_MIN <= lng_f <= LNG_MAX):
        return False, f"Longitude hors des bornes du Cameroun ({LNG_MIN}–{LNG_MAX})."
    return True, ""


def _haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Calcule la distance en km entre deux points GPS (formule Haversine)."""
    from math import radians, sin, cos, sqrt, atan2
    R = 6371.0
    dlat = radians(lat2 - lat1)
    dlng = radians(lng2 - lng1)
    a = sin(dlat/2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlng/2)**2
    return R * 2 * atan2(sqrt(a), sqrt(1 - a))


# ════════════════════════════════════════════════════════════════════════════
# Tests de validation
# ════════════════════════════════════════════════════════════════════════════

def test_valid_cameroon_coordinates():
    """Coordonnées de Yaoundé → acceptées."""
    valid, err = _validate_coords(3.84800000, 11.50210000)
    assert valid is True, f"Yaoundé doit être valide. Erreur: {err}"
    assert err == ""

def test_valid_douala_coordinates():
    """Coordonnées de Douala → acceptées."""
    valid, err = _validate_coords(4.04800000, 9.70120000)
    assert valid is True, f"Douala doit être valide. Erreur: {err}"

def test_invalid_lat_too_low():
    """Latitude trop basse (0.5) → refusée."""
    valid, err = _validate_coords(0.5, 11.50)
    assert valid is False, "Latitude 0.5 doit être rejetée (hors Cameroun)."
    assert "Latitude" in err

def test_invalid_lat_too_high():
    """Latitude trop haute (15.0) → refusée."""
    valid, err = _validate_coords(15.0, 11.50)
    assert valid is False, "Latitude 15.0 doit être rejetée (hors Cameroun)."

def test_invalid_lng_too_low():
    """Longitude trop basse (7.0) → refusée."""
    valid, err = _validate_coords(3.84, 7.0)
    assert valid is False, "Longitude 7.0 doit être rejetée (hors Cameroun)."
    assert "Longitude" in err

def test_invalid_lng_too_high():
    """Longitude trop haute (17.0) → refusée."""
    valid, err = _validate_coords(3.84, 17.0)
    assert valid is False, "Longitude 17.0 doit être rejetée."

def test_coordinates_edge_cases_min():
    """Coordonnées aux bornes minimales (1.6, 8.4) → acceptées."""
    valid, err = _validate_coords(LAT_MIN, LNG_MIN)
    assert valid is True, f"Bornes min doivent être valides. Erreur: {err}"

def test_coordinates_edge_cases_max():
    """Coordonnées aux bornes maximales (13.1, 16.2) → acceptées."""
    valid, err = _validate_coords(LAT_MAX, LNG_MAX)
    assert valid is True, f"Bornes max doivent être valides. Erreur: {err}"

def test_sql_injection_in_lat():
    """Injection SQL dans latitude → rejetée comme non-numérique (422)."""
    valid, err = _validate_coords("1 OR 1=1", 11.0)
    assert valid is False, "Une injection SQL doit être rejetée."
    assert "nombres" in err.lower()

def test_sql_injection_in_lng():
    """Injection SQL dans longitude → rejetée."""
    valid, err = _validate_coords(3.84, "11; DROP TABLE users;")
    assert valid is False, "Une injection SQL en longitude doit être rejetée."

def test_none_coordinates():
    """Coordonnées None → rejetées."""
    valid, err = _validate_coords(None, 11.0)
    assert valid is False

def test_haversine_yaounde_douala():
    """
    Distance Yaoundé → Douala doit être ~230 km.
    Vérifie l'algorithme Haversine avec des villes connues du Cameroun.
    """
    dist = _haversine_km(3.848, 11.502, 4.048, 9.701)
    assert 200 <= dist <= 260, (
        f"Distance Yaoundé-Douala attendue ~230km, calculée {dist:.1f}km."
    )

def test_haversine_same_point():
    """Distance entre un point et lui-même → 0."""
    dist = _haversine_km(3.848, 11.502, 3.848, 11.502)
    assert dist < 0.001, f"Distance avec soi-même doit être ~0, obtenu {dist}."

def test_haversine_short_distance_yaounde():
    """Distance entre deux points proches à Yaoundé → quelques km."""
    # Pharmacie du Centre vs Pharmacie Bastos (Yaoundé)
    dist = _haversine_km(3.86734800, 11.51820000, 3.88010000, 11.51390000)
    assert 0.5 <= dist <= 5, (
        f"Deux pharmacies de Yaoundé doivent être à 1-3km, obtenu {dist:.2f}km."
    )
