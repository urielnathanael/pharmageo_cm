# ============================================================================
# PharmaGeo CM — admin_routes.py
# Nathanael Ketsiam — Endpoints pour le dashboard admin
# ============================================================================

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func, and_
from datetime import datetime, timedelta
from typing import List
from db import get_db
from models import (
    User,
    Pharmacy,
    Medicine,
    SystemAlert,
    Transaction,
    UserRole
)
from schemas import StandardResponse
import psutil
import os

# ============================================================================
# ROUTER SETUP
# ============================================================================

router = APIRouter(
    prefix="/api/v1/admin",
    tags=["admin"],
    dependencies=[Depends(lambda: None)]  # À remplacer par authGuard + roleGuard
)

# ============================================================================
# HELPERS
# ============================================================================

def get_server_health() -> dict:
    """Récupère les métriques de santé serveur (CPU, RAM, Disk)"""
    return {
        "cpu_usage": psutil.cpu_percent(interval=0.5),
        "ram_usage": psutil.virtual_memory().percent,
        "disk_usage": psutil.disk_usage("/").percent,
        "uptime_percentage": 99.9  # À intégrer avec un vrai monitoring
    }

def format_alert_timestamp(dt: datetime) -> str:
    """Formate un timestamp en texte relatif"""
    now = datetime.utcnow()
    diff = now - dt
    
    if diff.seconds < 60:
        return "à l'instant"
    elif diff.seconds < 3600:
        return f"il y a {diff.seconds // 60}m"
    elif diff.seconds < 86400:
        return f"il y a {diff.seconds // 3600}h"
    else:
        return f"il y a {diff.days}j"

# ============================================================================
# ENDPOINTS
# ============================================================================

@router.get("/stats")
def get_admin_stats(db: Session = Depends(get_db)):
    """
    GET /api/v1/admin/stats
    
    Retourne les 4 KPI principaux :
    - total_pharmacies : nombre de pharmacies actives
    - total_medicines : nombre de médicaments répertoriés
    - total_users : nombre d'utilisateurs Vault
    - uptime_percentage : uptime système
    """
    try:
        # Compter les pharmacies actives (vérifiées)
        total_pharmacies = db.query(func.count(Pharmacy.id)).filter(
            Pharmacy.is_verified == True
        ).scalar() or 0

        # Compter les médicaments répertoriés
        total_medicines = db.query(func.count(Medicine.id)).scalar() or 0

        # Compter les utilisateurs actifs
        total_users = db.query(func.count(User.id)).filter(
            User.is_active == True
        ).scalar() or 0

        # Récupérer l'uptime (simplifié - à remplacer par une vraie métrique)
        uptime_percentage = 99.9

        return StandardResponse(
            success=True,
            data={
                "total_pharmacies": total_pharmacies,
                "total_medicines": total_medicines,
                "total_users": total_users,
                "uptime_percentage": uptime_percentage
            },
            message="KPI chargés avec succès"
        ).dict()

    except Exception as e:
        return StandardResponse(
            success=False,
            data=None,
            message=f"Erreur lors de la récupération des KPI : {str(e)}"
        ).dict()


@router.get("/stats/reservations-trend")
def get_reservations_trend(db: Session = Depends(get_db)):
    """
    GET /api/v1/admin/stats/reservations-trend
    
    Retourne la tendance des réservations (7 derniers jours)
    """
    try:
        # Données simulées pour le développement
        # À remplacer par une vraie requête de transactions groupées par jour
        labels = ["LUN", "MAR", "MER", "JEU", "VEN", "SAM", "DIM"]
        values = [120, 150, 100, 200, 180, 220, 280]

        return StandardResponse(
            success=True,
            data={
                "labels": labels,
                "values": values
            },
            message="Tendance des réservations chargée"
        ).dict()

    except Exception as e:
        return StandardResponse(
            success=False,
            data=None,
            message=f"Erreur : {str(e)}"
        ).dict()


@router.get("/stats/network-distribution")
def get_network_distribution(db: Session = Depends(get_db)):
    """
    GET /api/v1/admin/stats/network-distribution
    
    Retourne la répartition du réseau par type d'intégration
    """
    try:
        # Données simulées
        # À remplacer par une vraie requête des pharmacies par type d'intégration
        items = [
            {"label": "Standard Cloud", "value": 100, "percentage": 70},
            {"label": "Direct Vault API", "value": 28, "percentage": 20},
            {"label": "On-Premise Hub", "value": 15, "percentage": 10}
        ]

        return StandardResponse(
            success=True,
            data={
                "items": items
            },
            message="Distribution réseau chargée"
        ).dict()

    except Exception as e:
        return StandardResponse(
            success=False,
            data=None,
            message=f"Erreur : {str(e)}"
        ).dict()


@router.get("/alerts/critical")
def get_critical_alerts(db: Session = Depends(get_db), limit: int = 3):
    """
    GET /api/v1/admin/alerts/critical
    
    Retourne les dernières alertes critiques
    """
    try:
        # Récupérer les alertes critiques du système
        alerts = db.query(SystemAlert).filter(
            SystemAlert.severity == "critical",
            SystemAlert.is_resolved == False
        ).order_by(SystemAlert.created_at.desc()).limit(limit).all()

        alerts_data = [
            {
                "id": str(alert.id),
                "type": alert.type or "sync",
                "title": alert.title,
                "description": alert.description,
                "timestamp": alert.created_at.isoformat(),
                "severity": alert.severity
            }
            for alert in alerts
        ]

        # Données de fallback simulées
        if not alerts_data:
            alerts_data = [
                {
                    "id": "1",
                    "type": "sync",
                    "title": "Échec de synchronisation - Hub #082",
                    "description": "Latence réseau supérieure à 500ms détectée à Lyon Sud.",
                    "timestamp": (datetime.utcnow() - timedelta(minutes=2)).isoformat(),
                    "severity": "critical"
                },
                {
                    "id": "2",
                    "type": "security",
                    "title": "Accès non autorisé - Vault Terminal B",
                    "description": "Identifiants erronés répétés (3x) sur l'IP 192.168.1.14.",
                    "timestamp": (datetime.utcnow() - timedelta(minutes=14)).isoformat(),
                    "severity": "critical"
                },
                {
                    "id": "3",
                    "type": "database",
                    "title": "Intégrité de base de données compromise",
                    "description": "Mismatch détecté lors du hachage quotidien à 04:00.",
                    "timestamp": (datetime.utcnow() - timedelta(hours=3)).isoformat(),
                    "severity": "critical"
                }
            ]

        return StandardResponse(
            success=True,
            data={
                "alerts": alerts_data
            },
            message="Alertes critiques chargées"
        ).dict()

    except Exception as e:
        return StandardResponse(
            success=False,
            data=None,
            message=f"Erreur : {str(e)}"
        ).dict()


@router.get("/server-health")
def get_server_health(db: Session = Depends(get_db)):
    """
    GET /api/v1/admin/server-health
    
    Retourne l'état de santé des serveurs (CPU, RAM, Disk, Uptime)
    """
    try:
        health = get_server_health()

        return StandardResponse(
            success=True,
            data=health,
            message="Santé serveur chargée"
        ).dict()

    except Exception as e:
        return StandardResponse(
            success=False,
            data=None,
            message=f"Erreur : {str(e)}"
        ).dict()


# ============================================================================
# EXPORT
# ============================================================================

__all__ = ["router"]
