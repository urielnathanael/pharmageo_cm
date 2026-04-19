# ============================================================
# PharmaGeo CM — Router : Gestion des pharmacies
# Fichier    : backend/app/routers/pharmacies.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Description: Inscription pharmacie partenaire, vérification admin
# ============================================================


import os
import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, UploadFile, File, status
from passlib.context import CryptContext
from pydantic import BaseModel, EmailStr, field_validator
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.models.models import (
    Pharmacy,
    VerificationStatus,
)
from app.models.models import User, UserRole
from app.services import audit_service
from app.utils.rate_limiter import (
    get_client_ip,
    get_current_user,
    get_user_agent,
    role_required,
)

router = APIRouter(prefix="/pharmacies", tags=["Pharmacies"])

_admin_or_super = role_required(UserRole.ADMIN, UserRole.SUPER_ADMIN)
pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ════════════════════════════════════════════════════════════════════════════
# Schémas Pydantic
# ════════════════════════════════════════════════════════════════════════════

class PharmacyRegisterRequest(BaseModel):
    """Demande d'inscription pharmacie partenaire."""
    name: str
    address: str
    latitude: float
    longitude: float
    phone: str
    whatsapp_number: Optional[str] = None
    owner_email: EmailStr
    owner_first_name: str
    owner_last_name: str
    owner_password: str
    licence_number: Optional[str] = None

    @field_validator("name")
    @classmethod
    def name_not_empty(cls, v: str) -> str:
        if len(v.strip()) < 3:
            raise ValueError("Le nom de la pharmacie doit contenir au moins 3 caractères.")
        return v.strip()

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        if not v.startswith("+237"):
            raise ValueError("Le numéro doit commencer par +237 (Cameroun).")
        if len(v) < 12 or len(v) > 15:
            raise ValueError("Numéro de téléphone invalide.")
        return v

    @field_validator("latitude")
    @classmethod
    def validate_lat(cls, v: float) -> float:
        if not (1.6 <= v <= 13.1):
            raise ValueError("Latitude hors bornes Cameroun (1.6-13.1)")
        return v

    @field_validator("longitude")
    @classmethod
    def validate_lng(cls, v: float) -> float:
        if not (8.4 <= v <= 16.2):
            raise ValueError("Longitude hors bornes Cameroun (8.4-16.2)")
        return v

    @field_validator("owner_password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Le mot de passe doit contenir au moins 8 caractères.")
        return v


class PharmacyResponse(BaseModel):
    """Réponse données pharmacie."""
    id: int
    name: str
    address: Optional[str] = None
    latitude: float
    longitude: float
    phone: Optional[str] = None
    whatsapp_number: Optional[str] = None
    owner_user_id: Optional[int] = None
    is_active: bool
    verification_status: str
    verified_at: Optional[str] = None
    reliability_score: float
    report_count: int
    created_at: str

    @classmethod
    def from_pharmacy(cls, p: Pharmacy) -> "PharmacyResponse":
        return cls(
            id=p.id,
            name=p.name,
            address=p.address,
            latitude=float(p.latitude),
            longitude=float(p.longitude),
            phone=p.phone,
            whatsapp_number=p.whatsapp_number,
            owner_user_id=p.owner_user_id,
            is_active=p.is_active,
            verification_status=p.verification_status.value if p.verification_status else "pending",
            verified_at=p.verified_at.isoformat() if p.verified_at else None,
            reliability_score=float(p.reliability_score),
            report_count=p.report_count,
            created_at=p.created_at.isoformat(),
        )


class PharmacyListResponse(BaseModel):
    """Liste paginée de pharmacies."""
    pharmacies: list[PharmacyResponse]
    total: int
    page: int
    pages: int


# ════════════════════════════════════════════════════════════════════════════
# Upload directory
# ════════════════════════════════════════════════════════════════════════════

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "uploads", "licences")
os.makedirs(UPLOAD_DIR, exist_ok=True)


# ════════════════════════════════════════════════════════════════════════════
# PUBLIC — Inscription pharmacie partenaire
# ════════════════════════════════════════════════════════════════════════════

@router.post("/register", status_code=status.HTTP_201_CREATED, summary="Inscription pharmacie partenaire")
async def register_pharmacy(
    body: PharmacyRegisterRequest,
    request: Request,
    licence_document: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
):
    """
    Permet à une pharmacie de s'inscrire comme partenaire.
    
    Crée un compte pharmacien + pharmacie avec statut 'pending'.
    L'admin devra vérifier et approuver la demande.
    """
    
    # Vérifier si email déjà utilisé
    existing_user = db.query(User).filter(
        User.email == body.owner_email,
        User.deleted_at.is_(None)
    ).first()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cet email est déjà utilisé par un autre compte."
        )
    
    # Vérifier si pharmacie existe déjà (par nom ou coordonnées)
    existing_pharmacy = db.query(Pharmacy).filter(
        Pharmacy.deleted_at.is_(None),
        or_(
            Pharmacy.name == body.name,
            (Pharmacy.latitude == body.latitude) & (Pharmacy.longitude == body.longitude),
        )
    ).first()
    
    if existing_pharmacy:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Une pharmacie avec ce nom ou ces coordonnées existe déjà."
        )
    
    # Sauvegarder document de licence si fourni
    licence_path = None
    if licence_document:
        # Validation type fichier
        allowed_types = ["application/pdf", "image/jpeg", "image/png"]
        if licence_document.content_type not in allowed_types:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Format de fichier non accepté. Utilisez PDF, JPEG ou PNG."
            )
        
        # Validation taille (max 5MB)
        content = await licence_document.read()
        if len(content) > 5 * 1024 * 1024:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Fichier trop volumineux (max 5MB)."
            )
        
        # Sauvegarder
        filename = f"{uuid.uuid4().hex}_{licence_document.filename}"
        filepath = os.path.join(UPLOAD_DIR, filename)
        
        with open(filepath, "wb") as f:
            f.write(content)
        
        licence_path = f"uploads/licences/{filename}"
    
    # Créer compte utilisateur pharmacien
    owner_user = User(
        email=body.owner_email,
        password_hash=pwd_ctx.hash(body.owner_password),
        first_name=body.owner_first_name,
        last_name=body.owner_last_name,
        phone=body.phone,
        role=UserRole.PHARMACIEN,
        is_active=True,
        is_verified=False,  # Nécessite vérification admin
        accepted_terms_at=datetime.now(timezone.utc),
    )
    
    db.add(owner_user)
    db.flush()
    
    # Créer pharmacie
    pharmacy = Pharmacy(
        name=body.name,
        address=body.address,
        latitude=body.latitude,
        longitude=body.longitude,
        phone=body.phone,
        whatsapp_number=body.whatsapp_number,
        owner_user_id=owner_user.id,
        is_active=False,  # Inactif jusqu'à vérification
        licence_document_path=licence_path,
        verification_status=VerificationStatus.PENDING,
        reliability_score=1.00,
        report_count=0,
    )
    
    db.add(pharmacy)
    db.commit()
    db.refresh(pharmacy)
    db.refresh(owner_user)
    
    # Audit log
    audit_service.log_action(
        db=db,
        user=owner_user,
        action="CREATE",
        table_name="pharmacies",
        record_id=pharmacy.id,
        old_value={},
        new_value={
            "name": pharmacy.name,
            "address": pharmacy.address,
            "verification_status": "pending",
        },
        description=f"Demande d'inscription pharmacie: {pharmacy.name}",
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )
    
    return {
        "success": True,
        "message": "Demande d'inscription envoyée avec succès. Un administrateur vérifiera votre pharmacie sous 24-48h.",
        "pharmacy_id": pharmacy.id,
        "user_id": owner_user.id,
        "verification_status": "pending",
    }


# ════════════════════════════════════════════════════════════════════════════
# ADMIN — Liste demandes en attente
# ════════════════════════════════════════════════════════════════════════════

@router.get("/pending", summary="Liste demandes en attente de vérification")
async def get_pending_pharmacies(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    actor: User = Depends(_admin_or_super),
):
    """Retourne les pharmacies en attente de vérification (ADMIN uniquement)."""
    
    query = db.query(Pharmacy).filter(
        Pharmacy.deleted_at.is_(None),
        Pharmacy.verification_status == VerificationStatus.PENDING,
    )
    
    total = query.count()
    pharmacies = (
        query
        .order_by(Pharmacy.created_at.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    
    return {
        "pharmacies": [PharmacyResponse.from_pharmacy(p) for p in pharmacies],
        "total": total,
        "page": page,
        "pages": max(1, -(-total // limit)),
    }


# ════════════════════════════════════════════════════════════════════════════
# ADMIN — Vérifier/approuver pharmacie
# ════════════════════════════════════════════════════════════════════════════

@router.post("/{pharmacy_id}/verify", summary="Approuver pharmacie (ADMIN)")
async def verify_pharmacy(
    pharmacy_id: int,
    request: Request,
    db: Session = Depends(get_db),
    actor: User = Depends(_admin_or_super),
):
    """Approuve une pharmacie et active le compte."""
    
    pharmacy = db.query(Pharmacy).filter(
        Pharmacy.id == pharmacy_id,
        Pharmacy.deleted_at.is_(None)
    ).first()
    
    if not pharmacy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pharmacie introuvable."
        )
    
    if pharmacy.verification_status == VerificationStatus.VERIFIED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cette pharmacie est déjà vérifiée."
        )
    
    # Mettre à jour pharmacie
    old_status = pharmacy.verification_status.value
    pharmacy.verification_status = VerificationStatus.VERIFIED
    pharmacy.verified_by = actor.id
    pharmacy.verified_at = datetime.now(timezone.utc)
    pharmacy.is_active = True
    
    # Activer le compte du propriétaire
    if pharmacy.owner_user_id:
        owner = db.query(User).filter(User.id == pharmacy.owner_user_id).first()
        if owner:
            owner.is_verified = True
            owner.is_active = True
    
    db.commit()
    
    # Audit log
    audit_service.log_action(
        db=db,
        user=actor,
        action="VERIFY_PHARMACY",
        table_name="pharmacies",
        record_id=pharmacy.id,
        old_value={"verification_status": old_status},
        new_value={
            "verification_status": "verified",
            "verified_by": actor.email,
        },
        description=f"Pharmacie vérifiée: {pharmacy.name} par {actor.email}",
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )
    
    return {
        "success": True,
        "message": f"Pharmacie '{pharmacy.name}' vérifiée et activée avec succès.",
        "pharmacy_id": pharmacy.id,
    }


# ════════════════════════════════════════════════════════════════════════════
# ADMIN — Rejeter pharmacie
# ════════════════════════════════════════════════════════════════════════════

@router.post("/{pharmacy_id}/reject", summary="Rejeter demande pharmacie (ADMIN)")
async def reject_pharmacy(
    pharmacy_id: int,
    request: Request,
    reason: str = Query(..., min_length=10, description="Motif du rejet"),
    db: Session = Depends(get_db),
    actor: User = Depends(_admin_or_super),
):
    """Rejette une demande d'inscription pharmacie."""
    
    pharmacy = db.query(Pharmacy).filter(
        Pharmacy.id == pharmacy_id,
        Pharmacy.deleted_at.is_(None)
    ).first()
    
    if not pharmacy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pharmacie introuvable."
        )
    
    if pharmacy.verification_status == VerificationStatus.REJECTED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cette pharmacie a déjà été rejetée."
        )
    
    old_status = pharmacy.verification_status.value
    pharmacy.verification_status = VerificationStatus.REJECTED
    pharmacy.is_active = False
    
    # Désactiver le compte du propriétaire
    if pharmacy.owner_user_id:
        owner = db.query(User).filter(User.id == pharmacy.owner_user_id).first()
        if owner:
            owner.is_active = False
    
    db.commit()
    
    # Audit log
    audit_service.log_action(
        db=db,
        user=actor,
        action="REJECT_PHARMACY",
        table_name="pharmacies",
        record_id=pharmacy.id,
        old_value={"verification_status": old_status},
        new_value={
            "verification_status": "rejected",
            "reason": reason,
        },
        description=f"Pharmacie rejetée: {pharmacy.name} — Motif: {reason}",
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )
    
    return {
        "success": True,
        "message": f"Demande de pharmacie '{pharmacy.name}' rejetée.",
        "pharmacy_id": pharmacy.id,
    }


# ════════════════════════════════════════════════════════════════════════════
# PUBLIC — Liste pharmacies vérifiées (pour carte)
# ════════════════════════════════════════════════════════════════════════════

@router.get("", summary="Liste pharmacies vérifiées (publique)")
async def list_verified_pharmacies(
    city: Optional[str] = Query(None, description="Filtrer par ville"),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """Retourne les pharmacies vérifiées et actives (pour affichage carte)."""
    
    query = db.query(Pharmacy).filter(
        Pharmacy.deleted_at.is_(None),
        Pharmacy.is_active == True,
        Pharmacy.verification_status == VerificationStatus.VERIFIED,
    )
    
    if city:
        query = query.filter(Pharmacy.address.ilike(f"%{city}%"))
    
    total = query.count()
    pharmacies = (
        query
        .order_by(Pharmacy.name)
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    
    return {
        "pharmacies": [PharmacyResponse.from_pharmacy(p) for p in pharmacies],
        "total": total,
        "page": page,
        "pages": max(1, -(-total // limit)),
    }


# ════════════════════════════════════════════════════════════════════════════
# ADMIN — Liste complète pharmacies (avec filtres)
# ════════════════════════════════════════════════════════════════════════════

@router.get("/admin/list", summary="Liste complète pharmacies (ADMIN)")
async def admin_list_pharmacies(
    status_filter: Optional[str] = Query(None, description="pending, verified, rejected"),
    city: Optional[str] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    actor: User = Depends(_admin_or_super),
):
    """Liste toutes les pharmacies avec filtres (ADMIN uniquement)."""
    
    query = db.query(Pharmacy).filter(Pharmacy.deleted_at.is_(None))
    
    if status_filter:
        try:
            status_enum = VerificationStatus(status_filter)
            query = query.filter(Pharmacy.verification_status == status_enum)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Statut invalide. Utilisez: pending, verified, rejected",
            )
    
    if city:
        query = query.filter(Pharmacy.address.ilike(f"%{city}%"))
    
    total = query.count()
    pharmacies = (
        query
        .order_by(Pharmacy.created_at.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    
    return {
        "pharmacies": [PharmacyResponse.from_pharmacy(p) for p in pharmacies],
        "total": total,
        "page": page,
        "pages": max(1, -(-total // limit)),
    }


# ════════════════════════════════════════════════════════════════════════════
# POST /pharmacies/{pharmacy_id}/deactivate — Désactiver une pharmacie (ADMIN)
# RÈGLE 2 : Jamais de suppression — désactivation uniquement (soft delete)
# RÈGLE 3 : Toute opération sensible est auditée
# ════════════════════════════════════════════════════════════════════════════

class DeactivateBody(BaseModel):
    reason: Optional[str] = None


@router.post("/{pharmacy_id}/deactivate", summary="Désactiver une pharmacie (ADMIN)")
async def deactivate_pharmacy(
    pharmacy_id: int,
    body: DeactivateBody = DeactivateBody(),
    request: Request = None,
    db: Session = Depends(get_db),
    actor: User = Depends(_admin_or_super),
):
    """
    Désactive une pharmacie sans la supprimer (soft disable).
    La pharmacie reste en base mais est retirée de la carte et des recherches.
    RÈGLE 2 : Jamais de delete() — is_active = False uniquement.
    """
    pharmacy = db.query(Pharmacy).filter(
        Pharmacy.id == pharmacy_id,
        Pharmacy.deleted_at.is_(None),
    ).first()
    if not pharmacy:
        raise HTTPException(status_code=404, detail="Pharmacie introuvable.")

    if not pharmacy.is_active:
        raise HTTPException(status_code=400, detail="Cette pharmacie est déjà inactive.")

    pharmacy.is_active = False

    audit_service.log_action(
        db=db, user=actor, action="PHARMACY_DEACTIVATE", table_name="pharmacies",
        record_id=pharmacy.id,
        old_value={"is_active": True},
        new_value={"is_active": False, "reason": body.reason},
        description=f"Désactivation pharmacie #{pharmacy_id} — {pharmacy.name}"
                    + (f" — Motif : {body.reason}" if body.reason else ""),
        ip_address=get_client_ip(request) if request else "unknown",
    )
    db.commit()

    return {
        "success": True,
        "data": {"id": pharmacy.id, "name": pharmacy.name, "is_active": False},
        "message": f"Pharmacie « {pharmacy.name} » désactivée.",
    }


# ════════════════════════════════════════════════════════════════════════════
# POST /pharmacies/{pharmacy_id}/activate — Réactiver une pharmacie (ADMIN)
# Symétrie métier avec deactivate — prévu pour l'UI admin
# ════════════════════════════════════════════════════════════════════════════

@router.post("/{pharmacy_id}/activate", summary="Réactiver une pharmacie (ADMIN)")
async def activate_pharmacy(
    pharmacy_id: int,
    request: Request = None,
    db: Session = Depends(get_db),
    actor: User = Depends(_admin_or_super),
):
    """Réactive une pharmacie précédemment désactivée."""
    pharmacy = db.query(Pharmacy).filter(
        Pharmacy.id == pharmacy_id,
        Pharmacy.deleted_at.is_(None),
    ).first()
    if not pharmacy:
        raise HTTPException(status_code=404, detail="Pharmacie introuvable.")

    if pharmacy.is_active:
        raise HTTPException(status_code=400, detail="Cette pharmacie est déjà active.")

    pharmacy.is_active = True

    audit_service.log_action(
        db=db, user=actor, action="PHARMACY_ACTIVATE", table_name="pharmacies",
        record_id=pharmacy.id,
        old_value={"is_active": False},
        new_value={"is_active": True},
        description=f"Réactivation pharmacie #{pharmacy_id} — {pharmacy.name}",
        ip_address=get_client_ip(request) if request else "unknown",
    )
    db.commit()

    return {
        "success": True,
        "data": {"id": pharmacy.id, "name": pharmacy.name, "is_active": True},
        "message": f"Pharmacie « {pharmacy.name} » réactivée.",
    }
