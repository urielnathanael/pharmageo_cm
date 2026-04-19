# ============================================================
# PharmaGeo CM — Router KYC (Vérification d'identité)
# Fichier    : backend/app/routers/kyc.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Description: Workflow KYC complet :
#   - POST /kyc/upload         → Patient uploade sa pièce d'identité
#   - GET  /kyc/status         → Patient consulte son statut KYC
#   - GET  /kyc/pending        → Admin liste les dossiers en attente
#   - POST /kyc/{id}/valider   → Admin valide un dossier KYC
#   - POST /kyc/{id}/rejeter   → Admin rejette avec motif obligatoire
# RÈGLE 8 skills : Documents KYC supprimés dans les 48h après validation
# RÈGLE 3 skills : Admin ne voit JAMAIS les numéros de pièce (hashés)
# ============================================================

from __future__ import annotations

import os
import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.models.models import User, UserRole, UserIdentity, ConsentLog
from app.services import audit_service
from app.services.unique_identity_service import creer_identite, get_piece_hash
from app.utils.rate_limiter import get_client_ip, get_current_user, role_required

router = APIRouter(prefix="/kyc", tags=["KYC"])

_admin_or_super = role_required(UserRole.ADMIN, UserRole.SUPER_ADMIN)

# Dossier temporaire pour les pièces (supprimé après validation)
KYC_TEMP_DIR = os.path.join(settings.UPLOAD_DIR, "kyc_temp")
os.makedirs(KYC_TEMP_DIR, exist_ok=True)

# Extensions acceptées
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".pdf"}
MAX_FILE_SIZE_MB   = 5


# ── Schémas ───────────────────────────────────────────────────────────────────

class RejectRequest(BaseModel):
    motif: str

    class Config:
        from_attributes = True


class KycStatusResponse(BaseModel):
    kyc_statut:  str
    kyc_valide_le: Optional[str] = None
    kyc_remarques: Optional[str] = None

    class Config:
        from_attributes = True


class KycAdminItem(BaseModel):
    id:            int
    user_id:       int
    user_email:    str
    user_nom:      str
    type_piece:    str
    kyc_statut:    str
    created_at:    str

    class Config:
        from_attributes = True


# ── Helpers ───────────────────────────────────────────────────────────────────

def _supprimer_fichier_kyc(chemin: str) -> None:
    """Supprime le document KYC — RÈGLE 8 : suppression dans les 48h après validation."""
    try:
        if chemin and os.path.exists(chemin):
            os.remove(chemin)
    except Exception:
        pass  # Ne pas planter si le fichier n'existe plus


# ════════════════════════════════════════════════════════════════════════════
# POST /kyc/upload — Patient uploade sa pièce d'identité
# ════════════════════════════════════════════════════════════════════════════

@router.post("/upload", summary="Uploader sa pièce d'identité (patient)")
async def upload_piece_identite(
    request:        Request,
    type_piece:     str      = Form(..., description="cni | passeport | sejour"),
    numero_piece:   str      = Form(..., description="Numéro de la pièce d'identité"),
    nom_piece:      str      = Form(...),
    prenom_piece:   str      = Form(...),
    date_naissance: str      = Form(..., description="Format: YYYY-MM-DD"),
    fichier:        UploadFile = File(...),
    db:             Session  = Depends(get_db),
    current_user:   User     = Depends(get_current_user),
):
    """
    Upload de la pièce d'identité pour démarrer le processus KYC.

    - Seul un patient peut initier son KYC
    - Si un KYC est déjà en attente ou validé → retourne le statut existant
    - Le fichier est stocké temporairement et supprimé après validation admin
    - Le numéro de pièce est IMMÉDIATEMENT hashé — jamais stocké en clair
    """
    ip = get_client_ip(request)

    # Vérifier rôle patient
    if current_user.role != UserRole.PATIENT:
        raise HTTPException(
            status_code = status.HTTP_403_FORBIDDEN,
            detail      = "Le KYC est réservé aux comptes patients.",
        )

    # Vérifier si KYC déjà existant
    existant = db.query(UserIdentity).filter(
        UserIdentity.user_id == current_user.id
    ).first()
    if existant:
        if existant.kyc_statut.value == "valide":
            return {"success": True, "data": {"statut": "valide"}, "message": "Votre identité est déjà vérifiée."}
        if existant.kyc_statut.value == "en_attente":
            return {"success": True, "data": {"statut": "en_attente"}, "message": "Votre dossier est en cours d'examen."}
        # Si rejeté → permettre une nouvelle soumission

    # Valider extension du fichier
    ext = os.path.splitext(fichier.filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code = status.HTTP_400_BAD_REQUEST,
            detail      = f"Format non accepté. Extensions valides : {', '.join(ALLOWED_EXTENSIONS)}",
        )

    # Valider taille (lecture partielle pour vérification)
    content = await fichier.read()
    if len(content) > MAX_FILE_SIZE_MB * 1024 * 1024:
        raise HTTPException(
            status_code = status.HTTP_400_BAD_REQUEST,
            detail      = f"Fichier trop volumineux. Maximum : {MAX_FILE_SIZE_MB} Mo",
        )

    # Valider date de naissance
    try:
        dob = datetime.strptime(date_naissance, "%Y-%m-%d")
        age = (datetime.now() - dob).days // 365
        if age < 18:
            raise HTTPException(
                status_code = status.HTTP_400_BAD_REQUEST,
                detail      = "Vous devez avoir au moins 18 ans pour créer un compte.",
            )
    except ValueError:
        raise HTTPException(
            status_code = status.HTTP_400_BAD_REQUEST,
            detail      = "Format de date invalide. Utilisez YYYY-MM-DD.",
        )

    # Sauvegarder le fichier temporairement
    filename  = f"kyc_{current_user.id}_{uuid.uuid4().hex}{ext}"
    file_path = os.path.join(KYC_TEMP_DIR, filename)
    with open(file_path, "wb") as f:
        f.write(content)

    # Créer l'entrée d'identité (hash immédiat du numéro de pièce)
    try:
        if existant and existant.kyc_statut.value == "rejete":
            # Mettre à jour le dossier rejeté
            existant.piece_hash     = get_piece_hash(numero_piece)
            existant.type_piece     = type_piece  # type: ignore
            existant.nom_piece      = nom_piece
            existant.prenom_piece   = prenom_piece
            existant.date_naissance = dob
            existant.kyc_statut     = "en_attente"  # type: ignore
            existant.kyc_remarques  = None
            identite = existant
        else:
            identite = creer_identite(
                db             = db,
                user_id        = current_user.id,
                type_piece     = type_piece,
                numero_piece   = numero_piece,
                nom_piece      = nom_piece,
                prenom_piece   = prenom_piece,
                date_naissance = dob,
            )
    except ValueError as e:
        _supprimer_fichier_kyc(file_path)
        raise HTTPException(status_code=400, detail=str(e))

    # Stocker le chemin temporaire dans les données contextuelles (pas dans user_identities)
    # Ce chemin sera utilisé par l'admin pour visualiser le document, puis supprimé
    audit_service.log_action(
        db          = db,
        user        = current_user,
        action      = "KYC_UPLOAD",
        table_name  = "user_identities",
        record_id   = identite.id,
        new_value   = {
            "type_piece":  type_piece,
            "kyc_statut":  "en_attente",
            "file_stored": filename,   # Nom fichier uniquement, pas le chemin complet
        },
        description = f"Upload pièce d'identité ({type_piece}) par {current_user.email}",
        ip_address  = ip,
    )

    db.commit()

    return {
        "success": True,
        "data":    {"statut": "en_attente", "identite_id": identite.id},
        "message": "Pièce d'identité reçue. L'examen prendra 24-48h ouvrées.",
    }


# ════════════════════════════════════════════════════════════════════════════
# GET /kyc/status — Patient consulte son statut KYC
# ════════════════════════════════════════════════════════════════════════════

@router.get("/status", summary="Consulter son statut KYC (patient)")
async def get_kyc_status(
    db:           Session = Depends(get_db),
    current_user: User    = Depends(get_current_user),
):
    identite = db.query(UserIdentity).filter(
        UserIdentity.user_id == current_user.id
    ).first()

    if not identite:
        return {
            "success": True,
            "data":    {"statut": "non_soumis"},
            "message": "Aucun document soumis.",
        }

    return {
        "success": True,
        "data": {
            "statut":       identite.kyc_statut.value,
            "type_piece":   identite.type_piece.value,
            "valide_le":    identite.kyc_valide_le.isoformat() if identite.kyc_valide_le else None,
            "remarques":    identite.kyc_remarques,
        },
        "message": f"Statut KYC : {identite.kyc_statut.value}",
    }


# ════════════════════════════════════════════════════════════════════════════
# GET /kyc/pending — Admin liste les dossiers KYC en attente
# RÈGLE 3 : Admin ne voit JAMAIS les numéros de pièce (hashés, non affichés)
# ════════════════════════════════════════════════════════════════════════════

@router.get("/pending", summary="Dossiers KYC en attente (admin)")
async def list_kyc_pending(
    page:  int     = 1,
    limit: int     = 20,
    db:    Session = Depends(get_db),
    actor: User    = Depends(_admin_or_super),
):
    """
    Liste les dossiers KYC en attente de validation.
    RÈGLE 3 : Les numéros de pièce (hashés) ne sont PAS retournés.
    Seules les métadonnées nécessaires à la validation sont exposées.
    """
    query = db.query(UserIdentity).filter(
        UserIdentity.kyc_statut == "en_attente"  # type: ignore
    )

    total   = query.count()
    dossiers = (
        query
        .order_by(UserIdentity.created_at.asc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    result = []
    for d in dossiers:
        user = db.query(User).filter(User.id == d.user_id).first()
        result.append({
            "id":          d.id,
            "user_id":     d.user_id,
            "user_email":  user.email      if user else "—",
            "user_nom":    user.full_name  if user else "—",
            "type_piece":  d.type_piece.value,
            "kyc_statut":  d.kyc_statut.value,
            "nom_piece":   d.nom_piece,     # Nom tel que sur la pièce
            "prenom_piece":d.prenom_piece,
            # piece_hash NON retourné (RÈGLE 3)
            "created_at":  d.created_at.isoformat(),
        })

    return {
        "success": True,
        "data":    {"dossiers": result, "total": total, "page": page},
        "message": f"{total} dossier(s) en attente.",
    }


# ════════════════════════════════════════════════════════════════════════════
# POST /kyc/{identite_id}/valider — Admin valide un dossier
# ════════════════════════════════════════════════════════════════════════════

@router.post("/{identite_id}/valider", summary="Valider un dossier KYC (admin)")
async def valider_kyc(
    identite_id: int,
    request:     Request,
    db:          Session = Depends(get_db),
    actor:       User    = Depends(_admin_or_super),
):
    """
    Valide le KYC d'un patient.
    - Marque l'identité comme validée
    - Met à jour User.is_verified = True
    - Supprime le fichier document temporaire (RÈGLE 8)
    - Log audit complet
    """
    ip = get_client_ip(request)

    identite = db.query(UserIdentity).filter(UserIdentity.id == identite_id).first()
    if not identite:
        raise HTTPException(status_code=404, detail="Dossier KYC introuvable.")
    if identite.kyc_statut.value == "valide":
        raise HTTPException(status_code=400, detail="Ce dossier est déjà validé.")

    user = db.query(User).filter(User.id == identite.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable.")

    # Valider l'identité
    identite.valider(par_admin_id=actor.id)

    # Mettre à jour le statut vérifié de l'utilisateur
    user.is_verified = True

    # Supprimer le fichier document temporaire (RÈGLE 8)
    filename = f"kyc_{user.id}_"
    kyc_dir  = KYC_TEMP_DIR
    if os.path.exists(kyc_dir):
        for f in os.listdir(kyc_dir):
            if f.startswith(filename):
                _supprimer_fichier_kyc(os.path.join(kyc_dir, f))

    audit_service.log_action(
        db          = db,
        user        = actor,
        action      = "KYC_VALIDATED",
        table_name  = "user_identities",
        record_id   = identite.id,
        description = f"KYC validé pour {user.email} par {actor.email}",
        ip_address  = ip,
    )

    db.commit()

    return {
        "success": True,
        "data":    {"user_id": user.id, "is_verified": True},
        "message": f"KYC de {user.email} validé. Document supprimé.",
    }


# ════════════════════════════════════════════════════════════════════════════
# POST /kyc/{identite_id}/rejeter — Admin rejette avec motif obligatoire
# ════════════════════════════════════════════════════════════════════════════

@router.post("/{identite_id}/rejeter", summary="Rejeter un dossier KYC (admin)")
async def rejeter_kyc(
    identite_id: int,
    body:        RejectRequest,
    request:     Request,
    db:          Session = Depends(get_db),
    actor:       User    = Depends(_admin_or_super),
):
    """
    Rejette le KYC d'un patient avec un motif obligatoire.
    Le patient peut resoumettre (jusqu'à 3 tentatives).
    """
    ip = get_client_ip(request)

    if not body.motif or len(body.motif.strip()) < 10:
        raise HTTPException(
            status_code = status.HTTP_400_BAD_REQUEST,
            detail      = "Le motif de rejet doit être explicite (min. 10 caractères).",
        )

    identite = db.query(UserIdentity).filter(UserIdentity.id == identite_id).first()
    if not identite:
        raise HTTPException(status_code=404, detail="Dossier KYC introuvable.")

    user = db.query(User).filter(User.id == identite.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable.")

    identite.rejeter(par_admin_id=actor.id, remarques=body.motif)

    audit_service.log_action(
        db          = db,
        user        = actor,
        action      = "KYC_REJECTED",
        table_name  = "user_identities",
        record_id   = identite.id,
        description = f"KYC rejeté pour {user.email} — motif : {body.motif}",
        ip_address  = ip,
    )

    db.commit()

    return {
        "success": True,
        "data":    {"user_id": user.id, "motif": body.motif},
        "message": f"KYC de {user.email} rejeté. L'utilisateur peut resoumettre.",
    }
