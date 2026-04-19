# ============================================================
# PharmaGeo CM — Router : Stats Admin & Alertes
# Fichier    : backend/app/routers/admin_stats.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Description: Dashboard statistiques admin + gestion alertes
# Préfixe    : /admin
# ============================================================

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, case
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.models import (
    AuditLog,
    ConnectionLog,
    ConnectionEventType,
    Medication,
    Pharmacy,
    PharmacyStock,
    SearchLog,
    StockAlert,
    VerificationStatus,
)
from app.models.models import User, UserRole
from app.utils.rate_limiter import role_required

router = APIRouter(prefix="/admin", tags=["Admin Stats"])

_admin_or_super = role_required(UserRole.ADMIN, UserRole.SUPER_ADMIN)


# ════════════════════════════════════════════════════════════════════════════
# GET /admin/stats — KPIs globaux (alias pour compatibilité frontend)
# ════════════════════════════════════════════════════════════════════════════

@router.get("/stats", summary="KPIs globaux (racine)")
async def get_admin_kpis(
    db:    Session = Depends(get_db),
    actor: User    = Depends(_admin_or_super),
):
    stats = await get_admin_dashboard_stats(db, actor)
    data = stats["data"]
    return {
        "success": True,
        "data": {
            "total_pharmacies": data["pharmacies"]["total"],
            "total_medicines":  data["stocks"]["total_medications"],
            "total_users":      data["users"]["total"],
            "uptime_percentage": 99.9, # Mock
        },
        "message": "KPIs chargés"
    }


# ════════════════════════════════════════════════════════════════════════════
# GET /admin/stats/reservations-trend
# ════════════════════════════════════════════════════════════════════════════

@router.get("/stats/reservations-trend", summary="Tendance des réservations")
async def get_reservations_trend(
    db:    Session = Depends(get_db),
    actor: User    = Depends(_admin_or_super),
):
    # Mock des données de tendance sur 7 jours
    return {
        "success": True,
        "data": {
            "labels": ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"],
            "values": [45, 52, 38, 65, 48, 70, 85]
        }
    }


# ════════════════════════════════════════════════════════════════════════════
# GET /admin/stats/network-distribution
# ════════════════════════════════════════════════════════════════════════════

@router.get("/stats/network-distribution", summary="Répartition du réseau")
async def get_network_distribution(
    db:    Session = Depends(get_db),
    actor: User    = Depends(_admin_or_super),
):
    return {
        "success": True,
        "data": {
            "items": [
                {"label": "Standard Cloud", "value": 70, "percentage": 70},
                {"label": "Direct Vault API", "value": 20, "percentage": 20},
                {"label": "On-Premise Hub", "value": 10, "percentage": 10}
            ]
        }
    }


# ════════════════════════════════════════════════════════════════════════════
# GET /admin/alerts/critical
# ════════════════════════════════════════════════════════════════════════════

@router.get("/alerts/critical", summary="Alertes critiques")
async def get_critical_alerts(
    db:    Session = Depends(get_db),
    actor: User    = Depends(_admin_or_super),
):
    # Retourne les 3 dernières alertes de stock non lues
    alerts = (
        db.query(StockAlert, Pharmacy, Medication)
        .join(Pharmacy,   StockAlert.pharmacy_id   == Pharmacy.id)
        .join(Medication, StockAlert.medication_id == Medication.id)
        .filter(StockAlert.is_read == False)
        .order_by(StockAlert.created_at.desc())
        .limit(3)
        .all()
    )
    
    return {
        "success": True,
        "data": {
            "alerts": [
                {
                    "id": str(a.id),
                    "type": "sync",
                    "title": f"Rupture {m.name}",
                    "description": f"Stock épuisé à {p.name}",
                    "timestamp": a.created_at.isoformat(),
                    "severity": "critical"
                }
                for a, p, m in alerts
            ]
        }
    }


# ════════════════════════════════════════════════════════════════════════════
# GET /admin/server-health
# ════════════════════════════════════════════════════════════════════════════

@router.get("/server-health", summary="Santé serveur")
async def get_server_health(
    actor: User = Depends(_admin_or_super),
):
    return {
        "success": True,
        "data": {
            "cpu_usage": 12,
            "ram_usage": 45,
            "disk_usage": 28,
            "uptime_percentage": 99.99
        }
    }


# ════════════════════════════════════════════════════════════════════════════
# GET /admin/stats/dashboard
# ════════════════════════════════════════════════════════════════════════════

@router.get("/stats/dashboard", summary="Statistiques complètes du dashboard admin")
async def get_admin_dashboard_stats(
    db:    Session = Depends(get_db),
    actor: User    = Depends(_admin_or_super),
):
    """
    Retourne les KPIs globaux de la plateforme :
    - Utilisateurs (total, actifs, nouveaux 30j)
    - Pharmacies (total, vérifiées, en attente)
    - Stocks (médicaments référencés, en rupture)
    - Activité (connexions 24h, recherches 7j)
    - Alertes de stock non traitées
    """
    now       = datetime.now(timezone.utc)
    since_30d = now - timedelta(days=30)
    since_7d  = now - timedelta(days=7)
    since_24h = now - timedelta(hours=24)

    # ── Utilisateurs ─────────────────────────────────────────────────────
    total_users = db.query(func.count(User.id)).filter(
        User.deleted_at.is_(None)
    ).scalar() or 0

    active_users = db.query(func.count(User.id)).filter(
        User.deleted_at.is_(None),
        User.is_active == True,    # noqa: E712
    ).scalar() or 0

    new_users_30d = db.query(func.count(User.id)).filter(
        User.created_at >= since_30d,
        User.deleted_at.is_(None),
    ).scalar() or 0

    users_by_role = db.query(
        User.role, func.count(User.id).label("cnt")
    ).filter(User.deleted_at.is_(None)).group_by(User.role).all()

    # ── Pharmacies ───────────────────────────────────────────────────────
    total_pharmacies = db.query(func.count(Pharmacy.id)).filter(
        Pharmacy.deleted_at.is_(None)
    ).scalar() or 0

    verified_pharmacies = db.query(func.count(Pharmacy.id)).filter(
        Pharmacy.deleted_at.is_(None),
        Pharmacy.verification_status == VerificationStatus.VERIFIED,
    ).scalar() or 0

    pending_pharmacies = db.query(func.count(Pharmacy.id)).filter(
        Pharmacy.deleted_at.is_(None),
        Pharmacy.verification_status == VerificationStatus.PENDING,
    ).scalar() or 0

    # ── Stocks ───────────────────────────────────────────────────────────
    total_medications = db.query(func.count(Medication.id)).filter(
        Medication.deleted_at.is_(None)
    ).scalar() or 0

    total_stocks = db.query(func.count(PharmacyStock.id)).filter(
        PharmacyStock.deleted_at.is_(None)
    ).scalar() or 0

    out_of_stock = db.query(func.count(PharmacyStock.id)).filter(
        PharmacyStock.deleted_at.is_(None),
        PharmacyStock.quantity == 0,
    ).scalar() or 0

    # ── Activité ─────────────────────────────────────────────────────────
    logins_24h = db.query(func.count(ConnectionLog.id)).filter(
        ConnectionLog.event_type == ConnectionEventType.LOGIN_SUCCESS,
        ConnectionLog.created_at >= since_24h,
    ).scalar() or 0

    failed_logins_24h = db.query(func.count(ConnectionLog.id)).filter(
        ConnectionLog.event_type == ConnectionEventType.LOGIN_FAILED,
        ConnectionLog.created_at >= since_24h,
    ).scalar() or 0

    searches_7d = db.query(func.count(SearchLog.id)).filter(
        SearchLog.created_at >= since_7d
    ).scalar() or 0

    # Top 5 médicaments recherchés
    top_searches = (
        db.query(SearchLog.medication_query, func.count(SearchLog.id).label("cnt"))
        .filter(
            SearchLog.medication_query.isnot(None),
            SearchLog.created_at >= since_7d,
        )
        .group_by(SearchLog.medication_query)
        .order_by(func.count(SearchLog.id).desc())
        .limit(5)
        .all()
    )

    # ── Alertes non lues ─────────────────────────────────────────────────
    unread_stock_alerts = db.query(func.count(StockAlert.id)).filter(
        StockAlert.is_read == False    # noqa: E712
    ).scalar() or 0

    # ── Dernières actions audit ───────────────────────────────────────────
    recent_audits = (
        db.query(AuditLog)
        .order_by(AuditLog.created_at.desc())
        .limit(5)
        .all()
    )

    return {
        "success": True,
        "data": {
            "users": {
                "total":      total_users,
                "active":     active_users,
                "new_30d":    new_users_30d,
                "by_role":    {r.value: c for r, c in users_by_role},
            },
            "pharmacies": {
                "total":    total_pharmacies,
                "verified": verified_pharmacies,
                "pending":  pending_pharmacies,
            },
            "stocks": {
                "total_medications": total_medications,
                "total_entries":     total_stocks,
                "out_of_stock":      out_of_stock,
                "availability_rate": round(
                    (total_stocks - out_of_stock) / total_stocks * 100, 1
                ) if total_stocks > 0 else 0,
            },
            "activity": {
                "logins_24h":        logins_24h,
                "failed_logins_24h": failed_logins_24h,
                "searches_7d":       searches_7d,
                "top_searches_7d":   [
                    {"query": r.medication_query, "count": r.cnt}
                    for r in top_searches
                ],
            },
            "alerts": {
                "unread_stock_alerts": unread_stock_alerts,
            },
            "recent_actions": [
                {
                    "id":          a.id,
                    "action":      a.action,
                    "user_email":  a.user_email,
                    "table_name":  a.table_name,
                    "description": a.description,
                    "created_at":  a.created_at.isoformat() if a.created_at else None,
                }
                for a in recent_audits
            ],
        },
        "message": "Statistiques chargées",
    }


# ════════════════════════════════════════════════════════════════════════════
# GET /admin/alertes — alertes de stock globales (admin)
# ════════════════════════════════════════════════════════════════════════════

@router.get("/alertes", summary="Toutes les alertes de stock (admin)")
async def get_all_alerts(
    db:    Session = Depends(get_db),
    actor: User    = Depends(_admin_or_super),
):
    """Retourne toutes les alertes de stock non lues de toutes les pharmacies."""
    alerts = (
        db.query(StockAlert, Pharmacy, Medication)
        .join(Pharmacy,   StockAlert.pharmacy_id   == Pharmacy.id)
        .join(Medication, StockAlert.medication_id == Medication.id)
        .filter(StockAlert.is_read == False)    # noqa: E712
        .order_by(StockAlert.created_at.desc())
        .limit(100)
        .all()
    )

    return {
        "success": True,
        "data": [
            {
                "id":              a.id,
                "pharmacy_id":     p.id,
                "pharmacy_name":   p.name,
                "medication_id":   m.id,
                "medication_name": m.name,
                "alert_type":      a.alert_type.value,
                "message":         a.message,
                "created_at":      a.created_at.isoformat(),
            }
            for a, p, m in alerts
        ],
        "total":   len(alerts),
        "message": f"{len(alerts)} alerte(s) non lue(s)",
    }
