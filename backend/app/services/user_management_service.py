# ============================================================
# PharmaGeo CM — Service de gestion des utilisateurs
# Fichier    : backend/app/services/user_management_service.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Description: CRUD complet + blacklist + exports PDF/Excel/CSV
#              Chaque action appelle audit_service.log_action()
# ============================================================

from __future__ import annotations

import csv
import io
import secrets
from datetime import datetime, timedelta, timezone

from loguru import logger
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
)
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.models import (
    AuditLog, ConnectionLog, PasswordResetToken, RefreshToken
)
from app.models.models import User, UserRole
from app.services import audit_service, connection_log_service
from app.services.notification_service import get_notification_sender


# ════════════════════════════════════════════════════════════════════════════
# Helpers internes
# ════════════════════════════════════════════════════════════════════════════

def _user_snapshot(user: User) -> dict:
    """Retourne un dict JSON-sérialisable de l'état courant d'un utilisateur."""
    return {
        "id":             user.id,
        "email":          user.email,
        "first_name":     user.first_name,
        "last_name":      user.last_name,
        "phone":          user.phone,
        "role":           user.role.value,
        "is_active":      user.is_active,
        "is_blacklisted": user.is_blacklisted,
        "is_verified":    user.is_verified,
    }


def _assert_hierarchy(actor: User, target: User) -> None:
    """
    Vérifie que actor a le droit d'agir sur target.
      - Personne ne peut agir sur SUPER_ADMIN
      - ADMIN ne peut pas agir sur un autre ADMIN
      - Personne ne peut agir sur lui-même via ces endpoints
    """
    if target.role == UserRole.SUPER_ADMIN:
        raise PermissionError("Impossible d'agir sur un super-administrateur.")
    if actor.role == UserRole.ADMIN and target.role == UserRole.ADMIN:
        raise PermissionError("Un administrateur ne peut pas agir sur un autre administrateur.")
    if actor.id == target.id:
        raise PermissionError("Vous ne pouvez pas effectuer cette action sur votre propre compte.")


def _revoke_all_tokens(db: Session, user: User) -> None:
    """Révoque immédiatement tous les refresh tokens actifs d'un utilisateur."""
    db.query(RefreshToken).filter(
        RefreshToken.user_id    == user.id,
        RefreshToken.is_revoked == False,  # noqa: E712
    ).update({"is_revoked": True})


def _get_filtered_users(db: Session, filters: dict) -> list[User]:
    query = db.query(User).filter(User.deleted_at == None)  # noqa: E711
    if filters.get("role"):
        query = query.filter(User.role == filters["role"])
    if filters.get("is_active") is not None:
        query = query.filter(User.is_active == filters["is_active"])
    if filters.get("is_blacklisted") is not None:
        query = query.filter(User.is_blacklisted == filters["is_blacklisted"])
    return query.order_by(User.created_at.desc()).all()


# ════════════════════════════════════════════════════════════════════════════
# CREATE
# ════════════════════════════════════════════════════════════════════════════

def create_user(
    db:            Session,
    actor:         User,
    email:         str,
    password_hash: str,
    first_name:    str,
    last_name:     str,
    phone:         str | None,
    role:          UserRole,
    ip_address:    str | None = None,
    user_agent:    str | None = None,
) -> User:
    """
    Crée un utilisateur.
    SUPER_ADMIN → tous les rôles.
    ADMIN       → PHARMACIEN et PATIENT uniquement.
    """
    if actor.role == UserRole.ADMIN and role in (UserRole.ADMIN, UserRole.SUPER_ADMIN):
        raise PermissionError("Un administrateur ne peut pas créer un compte admin ou super-admin.")

    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise ValueError(f"L'email {email} est déjà utilisé.")

    user = User(
        email             = email,
        password_hash     = password_hash,
        first_name        = first_name,
        last_name         = last_name,
        phone             = phone,
        role              = role,
        is_active         = True,
        accepted_terms_at = datetime.now(timezone.utc),
        created_at        = datetime.now(timezone.utc),
    )
    db.add(user)
    db.flush()

    audit_service.log_action(
        db          = db,
        user        = actor,
        action      = "CREATE",
        table_name  = "users",
        record_id   = user.id,
        new_value   = _user_snapshot(user),
        description = f"Création du compte {email} (rôle: {role.value}) par {actor.email}",
        ip_address  = ip_address,
        user_agent  = user_agent,
    )

    db.commit()
    db.refresh(user)
    logger.info(f"[USER] Compte créé : {email} (rôle: {role.value}) par {actor.email}")
    return user


# ════════════════════════════════════════════════════════════════════════════
# UPDATE
# ════════════════════════════════════════════════════════════════════════════

def update_user(
    db:          Session,
    actor:       User,
    target_id:   int,
    first_name:  str | None = None,
    last_name:   str | None = None,
    phone:       str | None = None,
    avatar_url:  str | None = None,
    ip_address:  str | None = None,
    user_agent:  str | None = None,
) -> User:
    """Modifie les infos d'un utilisateur — PAS l'email ni le mot de passe."""
    target = db.query(User).filter(User.id == target_id, User.deleted_at == None).first()  # noqa
    if not target:
        raise ValueError("Utilisateur introuvable.")

    old = _user_snapshot(target)
    if first_name is not None:
        target.first_name = first_name
    if last_name is not None:
        target.last_name = last_name
    if phone is not None:
        target.phone = phone
    if avatar_url is not None:
        target.avatar_url = avatar_url
    target.updated_at = datetime.now(timezone.utc)

    audit_service.log_action(
        db=db, user=actor, action="UPDATE", table_name="users",
        record_id=target.id, old_value=old, new_value=_user_snapshot(target),
        description=f"Modification du profil de {target.email} par {actor.email}",
        ip_address=ip_address, user_agent=user_agent,
    )

    db.commit()
    db.refresh(target)
    return target


# ════════════════════════════════════════════════════════════════════════════
# ACTIVATE / DEACTIVATE
# ════════════════════════════════════════════════════════════════════════════

def activate_user(
    db: Session, actor: User, target_id: int,
    ip_address: str | None = None, user_agent: str | None = None,
) -> User:
    target = db.query(User).filter(User.id == target_id, User.deleted_at == None).first()  # noqa
    if not target:
        raise ValueError("Utilisateur introuvable.")
    _assert_hierarchy(actor, target)

    old = _user_snapshot(target)
    target.is_active  = True
    target.updated_at = datetime.now(timezone.utc)

    audit_service.log_action(
        db=db, user=actor, action="ACTIVATE", table_name="users",
        record_id=target.id, old_value=old, new_value=_user_snapshot(target),
        description=f"Réactivation du compte {target.email} par {actor.email}",
        ip_address=ip_address, user_agent=user_agent,
    )
    connection_log_service.log_account_unlocked(db, target.id, target.email, ip_address or "")

    db.commit()
    db.refresh(target)
    return target


def deactivate_user(
    db: Session, actor: User, target_id: int, reason: str,
    ip_address: str | None = None, user_agent: str | None = None,
) -> User:
    """
    Désactive un compte — NE PAS SUPPRIMER.
    ADMIN → PATIENT/PHARMACIEN | SUPER_ADMIN → ADMIN.
    Personne → SUPER_ADMIN.
    """
    target = db.query(User).filter(User.id == target_id, User.deleted_at == None).first()  # noqa
    if not target:
        raise ValueError("Utilisateur introuvable.")
    _assert_hierarchy(actor, target)

    old = _user_snapshot(target)
    target.deactivate(reason)

    audit_service.log_action(
        db=db, user=actor, action="DEACTIVATE", table_name="users",
        record_id=target.id, old_value=old, new_value=_user_snapshot(target),
        description=f"Désactivation de {target.email} — motif: {reason}",
        ip_address=ip_address, user_agent=user_agent,
    )
    _revoke_all_tokens(db, target)
    db.commit()
    db.refresh(target)
    return target


# ════════════════════════════════════════════════════════════════════════════
# BLACKLIST / UNBLACKLIST
# ════════════════════════════════════════════════════════════════════════════

def blacklist_user(
    db: Session, actor: User, target_id: int, reason: str,
    ip_address: str | None = None, user_agent: str | None = None,
) -> User:
    """Met en liste noire et révoque TOUS les refresh tokens immédiatement."""
    target = db.query(User).filter(User.id == target_id, User.deleted_at == None).first()  # noqa
    if not target:
        raise ValueError("Utilisateur introuvable.")
    _assert_hierarchy(actor, target)

    old = _user_snapshot(target)
    target.blacklist(reason=reason, by_user_id=actor.id)
    _revoke_all_tokens(db, target)

    audit_service.log_action(
        db=db, user=actor, action="BLACKLIST", table_name="users",
        record_id=target.id, old_value=old, new_value=_user_snapshot(target),
        description=f"Blacklist de {target.email} — motif: {reason}",
        ip_address=ip_address, user_agent=user_agent,
    )

    db.commit()
    db.refresh(target)
    logger.warning(f"[BLACKLIST] {target.email} blacklisté par {actor.email} — {reason}")
    return target


def unblacklist_user(
    db: Session, actor: User, target_id: int,
    ip_address: str | None = None, user_agent: str | None = None,
) -> User:
    target = db.query(User).filter(User.id == target_id, User.deleted_at == None).first()  # noqa
    if not target:
        raise ValueError("Utilisateur introuvable.")
    _assert_hierarchy(actor, target)

    old = _user_snapshot(target)
    target.unblacklist()
    target.is_active = True

    audit_service.log_action(
        db=db, user=actor, action="UNBLACKLIST", table_name="users",
        record_id=target.id, old_value=old, new_value=_user_snapshot(target),
        description=f"Retrait de blacklist pour {target.email} par {actor.email}",
        ip_address=ip_address, user_agent=user_agent,
    )

    db.commit()
    db.refresh(target)
    return target


# ════════════════════════════════════════════════════════════════════════════
# SEARCH
# ════════════════════════════════════════════════════════════════════════════

def search_users(
    db:             Session,
    q:              str | None      = None,
    role:           UserRole | None = None,
    is_active:      bool | None     = None,
    is_blacklisted: bool | None     = None,
    date_from:      datetime | None = None,
    date_to:        datetime | None = None,
    page:           int             = 1,
    limit:          int             = 20,
) -> dict:
    """Recherche multicritères LIKE insensible à la casse."""
    query = db.query(User).filter(User.deleted_at == None)  # noqa

    if q:
        pattern = f"%{q}%"
        query = query.filter(or_(
            func.lower(User.email).like(func.lower(pattern)),
            func.lower(User.first_name).like(func.lower(pattern)),
            func.lower(User.last_name).like(func.lower(pattern)),
            User.phone.like(pattern),
        ))
    if role is not None:
        query = query.filter(User.role == role)
    if is_active is not None:
        query = query.filter(User.is_active == is_active)
    if is_blacklisted is not None:
        query = query.filter(User.is_blacklisted == is_blacklisted)
    if date_from:
        query = query.filter(User.created_at >= date_from)
    if date_to:
        query = query.filter(User.created_at <= date_to)

    total = query.count()
    users = query.order_by(User.created_at.desc()).offset((page - 1) * limit).limit(limit).all()
    return {"users": users, "total": total, "page": page, "pages": max(1, -(-total // limit))}


# ════════════════════════════════════════════════════════════════════════════
# HISTORY
# ════════════════════════════════════════════════════════════════════════════

def get_user_history(db: Session, target_id: int, page: int = 1, limit: int = 20) -> dict:
    """Retourne audit_logs + connection_logs fusionnés, triés par date DESC."""
    audits = (
        db.query(AuditLog)
        .filter(AuditLog.user_id == target_id)
        .order_by(AuditLog.created_at.desc()).all()
    )
    connections = (
        db.query(ConnectionLog)
        .filter(ConnectionLog.user_id == target_id)
        .order_by(ConnectionLog.created_at.desc()).all()
    )
    combined = sorted(
        [{"type": "audit", "data": a} for a in audits] +
        [{"type": "connection", "data": c} for c in connections],
        key=lambda x: x["data"].created_at, reverse=True,
    )
    total = len(combined)
    return {
        "history": combined[(page - 1) * limit: page * limit],
        "total": total, "page": page, "pages": max(1, -(-total // limit)),
    }


# ════════════════════════════════════════════════════════════════════════════
# RESET PASSWORD (admin-forced)
# ════════════════════════════════════════════════════════════════════════════

def admin_reset_password(
    db: Session, actor: User, target_id: int,
    ip_address: str | None = None, user_agent: str | None = None,
) -> str:
    target = db.query(User).filter(User.id == target_id, User.deleted_at == None).first()  # noqa
    if not target:
        raise ValueError("Utilisateur introuvable.")

    token   = secrets.token_urlsafe(48)
    expires = datetime.now(timezone.utc) + timedelta(hours=24)

    db.add(PasswordResetToken(user_id=target.id, token=token, expires_at=expires))

    audit_service.log_action(
        db=db, user=actor, action="PASSWORD_RESET_FORCED", table_name="users",
        record_id=target.id,
        description=f"Reset forcé pour {target.email} par {actor.email}",
        ip_address=ip_address, user_agent=user_agent,
    )

    reset_url = f"{settings.FRONTEND_URL}/reset-password?token={token}"
    get_notification_sender().send(
        recipient=target.phone or target.email,
        message=(
            f"PharmaGeo CM : Réinitialisation de mot de passe demandée par un administrateur. "
            f"Lien : {reset_url} (valide 24h)"
        ),
    )

    db.commit()
    return token


# ════════════════════════════════════════════════════════════════════════════
# EXPORT PDF
# ════════════════════════════════════════════════════════════════════════════

def export_users_pdf(db: Session, actor: User, filters: dict | None = None) -> bytes:
    """
    PDF ReportLab — en-tête PharmaGeo CM + admin exporteur.
    Auteur dans les métadonnées : Nathanael Ketsiam.
    """
    users   = _get_filtered_users(db, filters or {})
    buffer  = io.BytesIO()
    styles  = getSampleStyleSheet()

    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        rightMargin=1.5*cm, leftMargin=1.5*cm,
        topMargin=2*cm, bottomMargin=2*cm,
        title="PharmaGeo CM — Liste des utilisateurs",
        author="Nathanael Ketsiam",
    )

    elements = [
        Paragraph(
            "<b>PharmaGeo CM — Liste des utilisateurs</b>",
            ParagraphStyle("t", parent=styles["Title"], fontSize=16, spaceAfter=4),
        ),
        Paragraph(
            f"Généré par : {actor.full_name} ({actor.email})  |  "
            f"Date : {datetime.now(timezone.utc).strftime('%d/%m/%Y %H:%M')} UTC",
            ParagraphStyle("m", parent=styles["Normal"], fontSize=9,
                           textColor=colors.grey, spaceAfter=12),
        ),
        Spacer(1, 0.3*cm),
    ]

    if filters:
        fstr = "  ".join(f"{k}: {v}" for k, v in filters.items() if v is not None)
        if fstr:
            elements.insert(2, Paragraph(
                f"Filtres : {fstr}",
                ParagraphStyle("f", parent=styles["Normal"], fontSize=8,
                               textColor=colors.darkblue, spaceAfter=8),
            ))

    rows = [["Nom", "Email", "Rôle", "Statut", "Inscription", "Dernière connexion"]]
    for u in users:
        statut = "Blacklisté" if u.is_blacklisted else ("Actif" if u.is_active else "Désactivé")
        rows.append([
            u.full_name, u.email, u.role.value, statut,
            u.created_at.strftime("%d/%m/%Y")           if u.created_at    else "-",
            u.last_login_at.strftime("%d/%m/%Y %H:%M")  if u.last_login_at else "-",
        ])

    t = Table(rows, colWidths=[3.5*cm, 5.5*cm, 2.5*cm, 2.5*cm, 2.5*cm, 3.5*cm], repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, 0),  colors.HexColor("#1a3c5e")),
        ("TEXTCOLOR",     (0, 0), (-1, 0),  colors.white),
        ("FONTNAME",      (0, 0), (-1, 0),  "Helvetica-Bold"),
        ("FONTSIZE",      (0, 0), (-1, -1), 8),
        ("ROWBACKGROUNDS",(0, 1), (-1, -1), [colors.white, colors.HexColor("#f0f4f8")]),
        ("GRID",          (0, 0), (-1, -1), 0.25, colors.HexColor("#cccccc")),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING",    (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    elements.append(t)
    elements.append(Spacer(1, 0.5*cm))
    elements.append(Paragraph(
        f"Total : {len(users)} utilisateur(s)  —  Nathanael Ketsiam  —  PharmaGeo CM v1.0",
        ParagraphStyle("foot", parent=styles["Normal"], fontSize=7, textColor=colors.grey),
    ))

    def _page_number(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(colors.grey)
        canvas.drawRightString(A4[0] - 1.5*cm, 1*cm, f"Page {doc.page}")
        canvas.restoreState()

    doc.build(elements, onFirstPage=_page_number, onLaterPages=_page_number)
    return buffer.getvalue()


# ════════════════════════════════════════════════════════════════════════════
# EXPORT EXCEL
# ════════════════════════════════════════════════════════════════════════════

def export_users_excel(db: Session, actor: User, filters: dict | None = None) -> bytes:
    """
    Excel openpyxl — Onglet 1 : utilisateurs / Onglet 2 : statistiques.
    """
    users = _get_filtered_users(db, filters or {})
    wb    = Workbook()
    ws1   = wb.active
    ws1.title = "Utilisateurs"

    hdr_font  = Font(bold=True, color="FFFFFF", size=10)
    hdr_fill  = PatternFill("solid", fgColor="1A3C5E")
    hdr_align = Alignment(horizontal="center", vertical="center")
    alt_fill  = PatternFill("solid", fgColor="EFF4F8")

    headers = [
        "ID", "Nom", "Prénom", "Email", "Rôle", "Téléphone",
        "Statut", "Blacklisté", "Vérifié",
        "Inscription", "Dernière connexion", "IP dernière co.",
        "Nb connexions",
    ]
    for col, h in enumerate(headers, 1):
        c = ws1.cell(row=1, column=col, value=h)
        c.font = hdr_font; c.fill = hdr_fill; c.alignment = hdr_align

    for row, u in enumerate(users, 2):
        statut = "Blacklisté" if u.is_blacklisted else ("Actif" if u.is_active else "Désactivé")
        ws1.append([
            u.id, u.last_name, u.first_name, u.email, u.role.value, u.phone or "",
            statut,
            "Oui" if u.is_blacklisted else "Non",
            "Oui" if u.is_verified    else "Non",
            u.created_at.strftime("%d/%m/%Y %H:%M")    if u.created_at    else "",
            u.last_login_at.strftime("%d/%m/%Y %H:%M") if u.last_login_at else "",
            u.last_login_ip or "",
            u.login_count,
        ])
        if row % 2 == 0:
            for col in range(1, len(headers) + 1):
                ws1.cell(row=row, column=col).fill = alt_fill

    for col in ws1.columns:
        ws1.column_dimensions[col[0].column_letter].width = min(
            max(len(str(c.value or "")) for c in col) + 4, 40
        )

    # Onglet 2 — Statistiques
    ws2 = wb.create_sheet("Statistiques")
    ws2["A1"] = "Statistiques PharmaGeo CM"
    ws2["A1"].font = Font(bold=True, size=13)
    ws2["A2"] = (
        f"Exporté par {actor.full_name} "
        f"le {datetime.now(timezone.utc).strftime('%d/%m/%Y %H:%M')} UTC — Nathanael Ketsiam"
    )
    ws2["A2"].font = Font(italic=True, size=8, color="888888")

    ws2["A4"] = "Par rôle"; ws2["A4"].font = Font(bold=True)
    role_counts: dict[str, int] = {}
    for u in users:
        role_counts[u.role.value] = role_counts.get(u.role.value, 0) + 1
    for i, (r, c) in enumerate(role_counts.items(), 5):
        ws2[f"A{i}"] = r; ws2[f"B{i}"] = c

    ws2["D4"] = "Par statut"; ws2["D4"].font = Font(bold=True)
    for i, (label, cnt) in enumerate([
        ("Actifs",      sum(1 for u in users if u.is_active and not u.is_blacklisted)),
        ("Désactivés",  sum(1 for u in users if not u.is_active)),
        ("Blacklistés", sum(1 for u in users if u.is_blacklisted)),
    ], 5):
        ws2[f"D{i}"] = label; ws2[f"E{i}"] = cnt

    ws2["G4"] = "Inscriptions / mois"; ws2["G4"].font = Font(bold=True)
    month_counts: dict[str, int] = {}
    for u in users:
        if u.created_at:
            k = u.created_at.strftime("%Y-%m")
            month_counts[k] = month_counts.get(k, 0) + 1
    for i, (m, c) in enumerate(sorted(month_counts.items())[-12:], 5):
        ws2[f"G{i}"] = m; ws2[f"H{i}"] = c

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


# ════════════════════════════════════════════════════════════════════════════
# EXPORT CSV
# ════════════════════════════════════════════════════════════════════════════

def export_users_csv(db: Session, filters: dict | None = None) -> bytes:
    """CSV UTF-8 BOM (compatible Excel camerounais), séparateur point-virgule."""
    users  = _get_filtered_users(db, filters or {})
    output = io.StringIO()
    writer = csv.writer(output, delimiter=";", quoting=csv.QUOTE_ALL)

    writer.writerow([
        "ID", "Nom", "Prénom", "Email", "Rôle", "Téléphone",
        "Statut", "Blacklisté", "Vérifié",
        "Date inscription", "Dernière connexion", "IP dernière connexion",
        "Nb connexions",
    ])
    for u in users:
        statut = "Blacklisté" if u.is_blacklisted else ("Actif" if u.is_active else "Désactivé")
        writer.writerow([
            u.id, u.last_name, u.first_name, u.email, u.role.value, u.phone or "",
            statut,
            "Oui" if u.is_blacklisted else "Non",
            "Oui" if u.is_verified    else "Non",
            u.created_at.strftime("%d/%m/%Y %H:%M")    if u.created_at    else "",
            u.last_login_at.strftime("%d/%m/%Y %H:%M") if u.last_login_at else "",
            u.last_login_ip or "",
            u.login_count,
        ])

    return b"\xef\xbb\xbf" + output.getvalue().encode("utf-8")
