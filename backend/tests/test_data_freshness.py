# ============================================================
# PharmaGeo CM — Tests fraîcheur des données de stock
# Fichier    : backend/tests/test_data_freshness.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Description: Valide le calcul du badge de fraîcheur des stocks.
#              Un stock non mis à jour depuis 72h doit être signalé.
# ============================================================

from __future__ import annotations
from datetime import datetime, timedelta, timezone


# ════════════════════════════════════════════════════════════════════════════
# Logique de fraîcheur (reproduit celle du backend/frontend)
# ════════════════════════════════════════════════════════════════════════════

FRESHNESS_THRESHOLDS = {
    "fresh":   6,   # < 6h  → vert
    "stale":   24,  # < 24h → orange
    "old":     72,  # < 72h → gris
    # >= 72h   → expiré / rouge
}


def _compute_freshness(updated_at: datetime, now: datetime | None = None) -> dict:
    """
    Calcule le badge de fraîcheur d'un stock.
    Retourne { hours_ago: float, status: str, label: str }
    """
    if now is None:
        now = datetime.now(timezone.utc)

    # Normaliser en aware
    if updated_at.tzinfo is None:
        updated_at = updated_at.replace(tzinfo=timezone.utc)

    hours_ago = (now - updated_at).total_seconds() / 3600

    if hours_ago < FRESHNESS_THRESHOLDS["fresh"]:
        status, label = "fresh",   "Mis à jour récemment"
    elif hours_ago < FRESHNESS_THRESHOLDS["stale"]:
        status, label = "stale",   "Données du jour"
    elif hours_ago < FRESHNESS_THRESHOLDS["old"]:
        status, label = "old",     "Données anciennes"
    else:
        status, label = "expired", "Données non vérifiées"

    return {"hours_ago": round(hours_ago, 1), "status": status, "label": label}


# ════════════════════════════════════════════════════════════════════════════
# Tests
# ════════════════════════════════════════════════════════════════════════════

def test_freshness_fresh():
    """Stock mis à jour il y a 2h → statut 'fresh'."""
    now        = datetime.now(timezone.utc)
    updated_at = now - timedelta(hours=2)
    result     = _compute_freshness(updated_at, now)
    assert result["status"] == "fresh", (
        f"2h de délai → 'fresh' attendu, obtenu '{result['status']}'."
    )
    assert result["hours_ago"] < 6

def test_freshness_just_at_fresh_limit():
    """Stock mis à jour il y a exactement 6h → stale (limite exclusive)."""
    now        = datetime.now(timezone.utc)
    updated_at = now - timedelta(hours=6)
    result     = _compute_freshness(updated_at, now)
    assert result["status"] == "stale", (
        "6h exactement → 'stale' (limite exclusive de 'fresh')."
    )

def test_freshness_stale():
    """Stock mis à jour il y a 15h → statut 'stale'."""
    now        = datetime.now(timezone.utc)
    updated_at = now - timedelta(hours=15)
    result     = _compute_freshness(updated_at, now)
    assert result["status"] == "stale", (
        f"15h de délai → 'stale' attendu, obtenu '{result['status']}'."
    )
    assert 6 <= result["hours_ago"] < 24

def test_freshness_old():
    """Stock mis à jour il y a 30h → statut 'old'."""
    now        = datetime.now(timezone.utc)
    updated_at = now - timedelta(hours=30)
    result     = _compute_freshness(updated_at, now)
    assert result["status"] == "old", (
        f"30h de délai → 'old' attendu, obtenu '{result['status']}'."
    )
    assert 24 <= result["hours_ago"] < 72

def test_freshness_expired():
    """Stock mis à jour il y a 80h → statut 'expired'."""
    now        = datetime.now(timezone.utc)
    updated_at = now - timedelta(hours=80)
    result     = _compute_freshness(updated_at, now)
    assert result["status"] == "expired", (
        f"80h de délai → 'expired' attendu, obtenu '{result['status']}'."
    )
    assert result["hours_ago"] >= 72

def test_freshness_just_expired():
    """Stock mis à jour il y a exactement 72h → 'expired'."""
    now        = datetime.now(timezone.utc)
    updated_at = now - timedelta(hours=72)
    result     = _compute_freshness(updated_at, now)
    assert result["status"] == "expired", (
        "72h exactement → 'expired'."
    )

def test_freshness_very_recent():
    """Stock mis à jour il y a 5 minutes → 'fresh'."""
    now        = datetime.now(timezone.utc)
    updated_at = now - timedelta(minutes=5)
    result     = _compute_freshness(updated_at, now)
    assert result["status"] == "fresh"
    assert result["hours_ago"] < 1

def test_freshness_label_not_empty():
    """Chaque statut doit avoir un label non vide."""
    now = datetime.now(timezone.utc)
    for hours in [1, 12, 48, 100]:
        updated_at = now - timedelta(hours=hours)
        result     = _compute_freshness(updated_at, now)
        assert result["label"], f"Le label doit être non vide pour {hours}h."
        assert len(result["label"]) > 3

def test_freshness_handles_naive_datetime():
    """La fonction doit gérer les datetimes sans timezone (MySQL retourne naive)."""
    now        = datetime.now(timezone.utc)
    updated_at = datetime.now() - timedelta(hours=5)  # naive sans tz (simule retour MySQL)
    # Ne doit pas lever d'exception
    result = _compute_freshness(updated_at, now)
    assert result["status"] in ("fresh", "stale", "old", "expired")

def test_freshness_status_order():
    """Les seuils doivent être dans le bon ordre (fresh < stale < old < expired)."""
    assert FRESHNESS_THRESHOLDS["fresh"] < FRESHNESS_THRESHOLDS["stale"]
    assert FRESHNESS_THRESHOLDS["stale"] < FRESHNESS_THRESHOLDS["old"]
