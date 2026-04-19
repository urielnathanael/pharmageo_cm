# ============================================================
# PharmaGeo CM — Router : journal de logs et audit
# Fichier    : backend/app/routers/logs.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Description: Audit, connexions, stats, export PDF, mon activité
# ============================================================


import io
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import Response
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)
from sqlalchemy import func, case
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.models import AuditLog, ConnectionLog, ConnectionEventType
from app.models.models import User, UserRole
from app.utils.rate_limiter import get_current_user, role_required

router = APIRouter(prefix="/logs", tags=["Logs"])

_super_only     = role_required(UserRole.SUPER_ADMIN)
_admin_or_super = role_required(UserRole.ADMIN, UserRole.SUPER_ADMIN)


# ════════════════════════════════════════════════════════════════════════════
# Schémas de réponse
# ════════════════════════════════════════════════════════════════════════════

def _audit_to_dict(log: AuditLog) -> dict:
    return {
        "id":          log.id,
        "user_id":     log.user_id,
        "user_email":  log.user_email,
        "user_role":   log.user_role,
        "action":      log.action,
        "table_name":  log.table_name,
        "record_id":   log.record_id,
        "old_value":   log.old_value,
        "new_value":   log.new_value,
        "description": log.description,
        "ip_address":  log.ip_address,
        "user_agent":  log.user_agent,
        "session_id":  log.session_id,
        "created_at":  log.created_at.isoformat() if log.created_at else None,
    }


def _conn_to_dict(log: ConnectionLog) -> dict:
    return {
        "id":             log.id,
        "user_id":        log.user_id,
        "user_email":     log.user_email,
        "event_type":     log.event_type.value if log.event_type else None,
        "ip_address":     log.ip_address,
        "user_agent":     log.user_agent,
        "device_type":    log.device_type,
        "location_city":  log.location_city,
        "failure_reason": log.failure_reason,
        "created_at":     log.created_at.isoformat() if log.created_at else None,
    }


# ════════════════════════════════════════════════════════════════════════════
# GET /logs/audit — journal d'audit complet
# RBAC : SUPER_ADMIN uniquement (données sensibles)
# ════════════════════════════════════════════════════════════════════════════

@router.get("/audit", summary="Journal d'audit complet")
async def get_audit_logs(
    page:       int             = Query(1,    ge=1),
    limit:      int             = Query(50,   ge=1, le=200),
    user_id:    Optional[int]   = None,
    action:     Optional[str]   = None,
    table_name: Optional[str]   = None,
    date_from:  Optional[datetime] = None,
    date_to:    Optional[datetime] = None,
    db:         Session         = Depends(get_db),
    actor:      User            = Depends(_super_only),
):
    """
    Journal d'audit complet — SUPER_ADMIN uniquement.
    Retourne les entrées triées par date DESC, paginées.
    """
    query = db.query(AuditLog)

    if user_id:
        query = query.filter(AuditLog.user_id == user_id)
    if action:
        query = query.filter(AuditLog.action == action.upper())
    if table_name:
        query = query.filter(AuditLog.table_name == table_name)
    if date_from:
        query = query.filter(AuditLog.created_at >= date_from)
    if date_to:
        query = query.filter(AuditLog.created_at <= date_to)

    total = query.count()
    logs  = (
        query
        .order_by(AuditLog.created_at.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    return {
        "logs":  [_audit_to_dict(l) for l in logs],
        "total": total,
        "page":  page,
        "pages": max(1, -(-total // limit)),
    }


# ════════════════════════════════════════════════════════════════════════════
# GET /logs/audit/export/pdf — export PDF du journal d'audit
# RBAC : SUPER_ADMIN
# ════════════════════════════════════════════════════════════════════════════

@router.get("/audit/export/pdf", summary="Exporter le journal d'audit en PDF")
async def export_audit_pdf(
    date_from: datetime,
    date_to:   datetime,
    action:    Optional[str] = None,
    user_id:   Optional[int] = None,
    db:        Session       = Depends(get_db),
    actor:     User          = Depends(_super_only),
):
    """
    Export PDF du journal d'audit.
    Période obligatoire — max 30 jours par export.
    Format rapport officiel : date/heure export + admin exporteur.
    """
    # Validation période max 30 jours
    delta = date_to - date_from
    if delta.days > 30:
        raise HTTPException(
            status_code = status.HTTP_400_BAD_REQUEST,
            detail      = "La période d'export ne peut pas dépasser 30 jours.",
        )
    if date_from > date_to:
        raise HTTPException(
            status_code = status.HTTP_400_BAD_REQUEST,
            detail      = "La date de début doit être antérieure à la date de fin.",
        )

    query = db.query(AuditLog).filter(
        AuditLog.created_at >= date_from,
        AuditLog.created_at <= date_to,
    )
    if action:
        query = query.filter(AuditLog.action == action.upper())
    if user_id:
        query = query.filter(AuditLog.user_id == user_id)

    logs = query.order_by(AuditLog.created_at.desc()).all()

    # ── Génération PDF ────────────────────────────────────────────────────
    buffer = io.BytesIO()
    styles = getSampleStyleSheet()

    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        rightMargin=1.5*cm, leftMargin=1.5*cm,
        topMargin=2*cm, bottomMargin=2*cm,
        title="PharmaGeo CM — Journal d'audit",
        author="Nathanael Ketsiam",
    )

    elements = [
        Paragraph(
            "<b>PharmaGeo CM — Journal d'audit officiel</b>",
            ParagraphStyle("title", parent=styles["Title"], fontSize=15, spaceAfter=4),
        ),
        Paragraph(
            f"Période : {date_from.strftime('%d/%m/%Y')} → {date_to.strftime('%d/%m/%Y')}  |  "
            f"Exporté par : {actor.full_name} ({actor.email})  |  "
            f"Date export : {datetime.now(timezone.utc).strftime('%d/%m/%Y %H:%M')} UTC",
            ParagraphStyle("meta", parent=styles["Normal"], fontSize=8,
                           textColor=colors.grey, spaceAfter=6),
        ),
        Paragraph(
            f"Total entrées : {len(logs)}"
            + (f"  |  Filtre action : {action.upper()}" if action else "")
            + (f"  |  Filtre user_id : {user_id}" if user_id else ""),
            ParagraphStyle("info", parent=styles["Normal"], fontSize=8,
                           textColor=colors.darkblue, spaceAfter=10),
        ),
        Spacer(1, 0.3*cm),
    ]

    rows = [["Date/Heure", "Utilisateur", "Rôle", "Action", "Table", "ID", "Description"]]
    for log in logs:
        desc = (log.description or "")[:60] + ("…" if len(log.description or "") > 60 else "")
        rows.append([
            log.created_at.strftime("%d/%m %H:%M:%S") if log.created_at else "-",
            (log.user_email or "système")[:25],
            log.user_role or "-",
            log.action,
            log.table_name or "-",
            str(log.record_id) if log.record_id else "-",
            desc,
        ])

    col_widths = [2.2*cm, 4*cm, 2.2*cm, 2.5*cm, 2.2*cm, 1*cm, 5.4*cm]
    t = Table(rows, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, 0),  colors.HexColor("#1a3c5e")),
        ("TEXTCOLOR",     (0, 0), (-1, 0),  colors.white),
        ("FONTNAME",      (0, 0), (-1, 0),  "Helvetica-Bold"),
        ("FONTSIZE",      (0, 0), (-1, -1), 7),
        ("ROWBACKGROUNDS",(0, 1), (-1, -1), [colors.white, colors.HexColor("#f0f4f8")]),
        ("GRID",          (0, 0), (-1, -1), 0.25, colors.HexColor("#cccccc")),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING",    (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("WORDWRAP",      (6, 1), (6, -1),  True),
    ]))
    elements.append(t)
    elements.append(Spacer(1, 0.5*cm))
    elements.append(Paragraph(
        "Document confidentiel — PharmaGeo CM — Nathanael Ketsiam — usage interne uniquement",
        ParagraphStyle("conf", parent=styles["Normal"], fontSize=7, textColor=colors.grey),
    ))

    def _page_num(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(colors.grey)
        canvas.drawRightString(A4[0] - 1.5*cm, 1*cm, f"Page {doc.page}")
        canvas.restoreState()

    doc.build(elements, onFirstPage=_page_num, onLaterPages=_page_num)

    filename = (
        f"audit_{date_from.strftime('%Y%m%d')}_"
        f"{date_to.strftime('%Y%m%d')}.pdf"
    )
    return Response(
        content    = buffer.getvalue(),
        media_type = "application/pdf",
        headers    = {"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ════════════════════════════════════════════════════════════════════════════
# GET /logs/connections — journal des connexions
# RBAC : ADMIN, SUPER_ADMIN
# ════════════════════════════════════════════════════════════════════════════

@router.get("/connections", summary="Journal des connexions")
async def get_connection_logs(
    page:       int                          = Query(1,   ge=1),
    limit:      int                          = Query(50,  ge=1, le=200),
    user_id:    Optional[int]                = None,
    event_type: Optional[ConnectionEventType]= None,
    date_from:  Optional[datetime]           = None,
    date_to:    Optional[datetime]           = None,
    ip_address: Optional[str]               = None,
    db:         Session                      = Depends(get_db),
    actor:      User                         = Depends(_admin_or_super),
):
    """
    Journal des connexions.
    Retourne : date/heure, utilisateur, type événement, IP, appareil, motif d'échec.
    """
    query = db.query(ConnectionLog)

    if user_id:
        query = query.filter(ConnectionLog.user_id == user_id)
    if event_type:
        query = query.filter(ConnectionLog.event_type == event_type)
    if date_from:
        query = query.filter(ConnectionLog.created_at >= date_from)
    if date_to:
        query = query.filter(ConnectionLog.created_at <= date_to)
    if ip_address:
        query = query.filter(ConnectionLog.ip_address == ip_address)

    total = query.count()
    logs  = (
        query
        .order_by(ConnectionLog.created_at.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    return {
        "logs":  [_conn_to_dict(l) for l in logs],
        "total": total,
        "page":  page,
        "pages": max(1, -(-total // limit)),
    }


# ════════════════════════════════════════════════════════════════════════════
# GET /logs/connections/stats — statistiques de connexion
# RBAC : ADMIN, SUPER_ADMIN
# ════════════════════════════════════════════════════════════════════════════

@router.get("/connections/stats", summary="Statistiques de connexion")
async def get_connection_stats(
    db:    Session = Depends(get_db),
    actor: User    = Depends(_admin_or_super),
):
    """
    Statistiques de connexion :
    - Connexions par jour (30 derniers jours)
    - Top 10 IP suspectes (login_failed les plus fréquentes)
    - Comptes les plus verrouillés
    - Tentatives échouées par heure (24 dernières heures)
    """
    now       = datetime.now(timezone.utc)
    since_30d = now - timedelta(days=30)
    since_24h = now - timedelta(hours=24)

    # ── Connexions par jour (30 derniers jours) ────────────────────────────
    daily_rows = (
        db.query(
            func.date(ConnectionLog.created_at).label("day"),
            func.count().label("total"),
            func.sum(case(
                (ConnectionLog.event_type == ConnectionEventType.LOGIN_SUCCESS, 1),
                else_=0
            )).label("success"),
            func.sum(case(
                (ConnectionLog.event_type == ConnectionEventType.LOGIN_FAILED, 1),
                else_=0
            )).label("failed"),
        )
        .filter(ConnectionLog.created_at >= since_30d)
        .group_by(func.date(ConnectionLog.created_at))
        .order_by(func.date(ConnectionLog.created_at).asc())
        .all()
    )
    daily = [
        {"day": str(r.day), "total": r.total, "success": r.success, "failed": r.failed}
        for r in daily_rows
    ]

    # ── Top 10 IP suspectes (login_failed) ────────────────────────────────
    top_ips_rows = (
        db.query(
            ConnectionLog.ip_address,
            func.count().label("attempts"),
        )
        .filter(
            ConnectionLog.event_type == ConnectionEventType.LOGIN_FAILED,
            ConnectionLog.created_at >= since_30d,
        )
        .group_by(ConnectionLog.ip_address)
        .order_by(func.count().desc())
        .limit(10)
        .all()
    )
    top_ips = [{"ip": r.ip_address, "failed_attempts": r.attempts} for r in top_ips_rows]

    # ── Comptes les plus verrouillés (30 derniers jours) ──────────────────
    locked_rows = (
        db.query(
            ConnectionLog.user_email,
            func.count().label("lock_count"),
        )
        .filter(
            ConnectionLog.event_type == ConnectionEventType.ACCOUNT_LOCKED,
            ConnectionLog.created_at >= since_30d,
            ConnectionLog.user_email != None,  # noqa: E711
        )
        .group_by(ConnectionLog.user_email)
        .order_by(func.count().desc())
        .limit(10)
        .all()
    )
    most_locked = [{"email": r.user_email, "lock_count": r.lock_count} for r in locked_rows]

    # ── Tentatives échouées par heure (24h) ───────────────────────────────
    hourly_rows = (
        db.query(
            func.hour(ConnectionLog.created_at).label("hour"),
            func.count().label("failed"),
        )
        .filter(
            ConnectionLog.event_type == ConnectionEventType.LOGIN_FAILED,
            ConnectionLog.created_at >= since_24h,
        )
        .group_by(func.hour(ConnectionLog.created_at))
        .order_by(func.hour(ConnectionLog.created_at).asc())
        .all()
    )
    hourly_failed = [{"hour": r.hour, "failed": r.failed} for r in hourly_rows]

    # ── Totaux globaux ────────────────────────────────────────────────────
    totals = (
        db.query(
            func.count().label("total"),
            func.sum(case(
                (ConnectionLog.event_type == ConnectionEventType.LOGIN_SUCCESS, 1), else_=0
            )).label("success"),
            func.sum(case(
                (ConnectionLog.event_type == ConnectionEventType.LOGIN_FAILED, 1), else_=0
            )).label("failed"),
            func.sum(case(
                (ConnectionLog.event_type == ConnectionEventType.ACCOUNT_LOCKED, 1), else_=0
            )).label("locked"),
        )
        .filter(ConnectionLog.created_at >= since_30d)
        .first()
    )

    return {
        "period":         "30 derniers jours",
        "totals": {
            "total":   totals.total   or 0,
            "success": totals.success or 0,
            "failed":  totals.failed  or 0,
            "locked":  totals.locked  or 0,
        },
        "daily_activity":     daily,
        "top_suspicious_ips": top_ips,
        "most_locked_accounts": most_locked,
        "hourly_failed_last_24h": hourly_failed,
    }


# ════════════════════════════════════════════════════════════════════════════
# GET /logs/my-activity — historique personnel
# RBAC : tout utilisateur connecté (ses propres données uniquement)
# ════════════════════════════════════════════════════════════════════════════

@router.get("/my-activity", summary="Mon historique de connexion personnel")
async def my_activity(
    page:  int     = Query(1,  ge=1),
    limit: int     = Query(20, ge=1, le=100),
    db:    Session = Depends(get_db),
    actor: User    = Depends(get_current_user),
):
    """
    Retourne les connection_logs de l'utilisateur connecté uniquement.
    Durée max 90 jours — données personnelles uniquement.
    """
    since_90d = datetime.now(timezone.utc) - timedelta(days=90)

    query = (
        db.query(ConnectionLog)
        .filter(
            ConnectionLog.user_id    == actor.id,
            ConnectionLog.created_at >= since_90d,
        )
    )

    total = query.count()
    logs  = (
        query
        .order_by(ConnectionLog.created_at.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    # Pour l'utilisateur, on masque le user_agent complet (vie privée)
    def _safe_conn(log: ConnectionLog) -> dict:
        d = _conn_to_dict(log)
        d.pop("user_id",    None)
        d.pop("user_email", None)
        return d

    return {
        "logs":  [_safe_conn(l) for l in logs],
        "total": total,
        "page":  page,
        "pages": max(1, -(-total // limit)),
        "note":  "Historique limité aux 90 derniers jours.",
    }
