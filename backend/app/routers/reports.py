# ============================================================
# PharmaGeo CM — Router : Signalement d'erreurs de données
# Fichier    : backend/app/routers/reports.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Description: Permet aux utilisateurs de signaler une erreur
#              (stock erroné, pharmacie fermée, prix incorrect)
#              sans nécessiter d'être connecté.
# Préfixe    : /reports
# RÈGLE 10 : Données RGPD minimisées — email optionnel, non stocké en clair
# ============================================================

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.models import DataErrorReport, ErrorType, Pharmacy
from app.utils.rate_limiter import get_client_ip

router = APIRouter(prefix="/reports", tags=["Reports"])


# ════════════════════════════════════════════════════════════════════════════
# Schéma de la requête
# ════════════════════════════════════════════════════════════════════════════

class ErrorReportCreate(BaseModel):
    error_type:    ErrorType
    pharmacy_name: Optional[str] = None   # Nom libre si pas d'id connu
    pharmacy_id:   Optional[int] = None   # Id si connu (depuis la fiche pharmacie)
    description:   Optional[str] = None
    email:         Optional[str] = None   # Optionnel — pour suivi uniquement


# ════════════════════════════════════════════════════════════════════════════
# POST /reports/errors — Signaler une erreur (public, rate-limited)
# RÈGLE 10 : L'email n'est pas stocké en base — utilisé uniquement pour
#            envoyer un accusé de réception si souhaité (non implémenté ici)
# ════════════════════════════════════════════════════════════════════════════

@router.post("/errors", status_code=status.HTTP_201_CREATED,
             summary="Signaler une erreur de données (public)")
async def report_error(
    body:    ErrorReportCreate,
    request: Request,
    db:      Session = Depends(get_db),
):
    """
    Endpoint public permettant à n'importe quel visiteur de signaler
    une erreur sur une pharmacie (stock erroné, fermée, prix incorrect).
    L'email n'est pas persisté — RGPD/minimisation.
    """
    # Résoudre la pharmacie si un id est fourni
    pharmacy_id: Optional[int] = body.pharmacy_id

    if pharmacy_id is None and body.pharmacy_name:
        # Tentative de match approximatif par nom
        pharmacy = db.query(Pharmacy).filter(
            Pharmacy.name.ilike(f"%{body.pharmacy_name}%"),
            Pharmacy.deleted_at.is_(None),
        ).first()
        if pharmacy:
            pharmacy_id = pharmacy.id

    if pharmacy_id is None:
        # Signalement sans pharmacie identifiée — on prend la première comme fallback
        # ou on refuse poliment
        raise HTTPException(
            status_code=400,
            detail="Veuillez identifier la pharmacie concernée (nom ou identifiant).",
        )

    # Vérifier que la pharmacie existe bien
    pharmacy = db.query(Pharmacy).filter(
        Pharmacy.id == pharmacy_id,
        Pharmacy.deleted_at.is_(None),
    ).first()
    if not pharmacy:
        raise HTTPException(status_code=404, detail="Pharmacie introuvable.")

    report = DataErrorReport(
        pharmacy_id=pharmacy_id,
        error_type=body.error_type,
        description=body.description,
        # reporter_user_id reste None pour les signalements anonymes
        # email NON persisté (RGPD minimisation)
    )
    db.add(report)
    db.commit()
    db.refresh(report)

    return {
        "success": True,
        "data":    {"id": report.id},
        "message": "Signalement enregistré. Merci pour votre contribution !",
    }


# ════════════════════════════════════════════════════════════════════════════
# GET /reports/errors — Liste des signalements (ADMIN uniquement)
# ════════════════════════════════════════════════════════════════════════════

from app.models.models import User, UserRole
from app.utils.rate_limiter import role_required

_admin_only = role_required(UserRole.ADMIN, UserRole.SUPER_ADMIN)


@router.get("/errors", summary="Liste des signalements (ADMIN)")
async def list_reports(
    page:  int = 1,
    limit: int = 20,
    db:    Session = Depends(get_db),
    actor: User = Depends(_admin_only),
):
    """Retourne la liste des signalements d'erreurs (admin uniquement)."""
    total   = db.query(DataErrorReport).count()
    reports = (
        db.query(DataErrorReport)
        .order_by(DataErrorReport.created_at.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    return {
        "success": True,
        "data": [
            {
                "id":          r.id,
                "pharmacy_id": r.pharmacy_id,
                "error_type":  r.error_type.value,
                "description": r.description,
                "status":      r.status.value,
                "created_at":  r.created_at.isoformat(),
            }
            for r in reports
        ],
        "total": total,
        "page":  page,
        "pages": max(1, -(-total // limit)),
        "message": f"{total} signalement(s)",
    }
