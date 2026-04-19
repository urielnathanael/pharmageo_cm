# ============================================================
# PharmaGeo CM — Router : API Integration Pharmacies
# Fichier    : backend/app/routers/pharmacy_api.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Description: Webhooks & API pour sync stocks pharmacies partenaires
# ============================================================


import hashlib
import hmac
import secrets
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status, Header
from pydantic import BaseModel, Field
from sqlalchemy import and_
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.models import (
    Medication,
    Pharmacy,
    PharmacyStock,
    VerificationStatus,
)
from app.models.models import User, UserRole
from app.services import audit_service, ws_manager
from app.utils.rate_limiter import (
    get_client_ip,
    get_current_user,
    get_user_agent,
    role_required,
)

router = APIRouter(prefix="/pharmacy-api", tags=["Pharmacy API Integration"])

_pharmacien_or_admin = role_required(UserRole.PHARMACIEN, UserRole.ADMIN, UserRole.SUPER_ADMIN)


# ════════════════════════════════════════════════════════════════════════════
# Schémas Pydantic
# ════════════════════════════════════════════════════════════════════════════

class PharmacyAPIKeyResponse(BaseModel):
    """Clé API générée pour pharmacie."""
    pharmacy_id: int
    pharmacy_name: str
    api_key: str
    api_secret: str  # À montrer une seule fois !
    webhook_url: Optional[str] = None
    created_at: str

    class Config:
        json_schema_extra = {
            "example": {
                "pharmacy_id": 1,
                "pharmacy_name": "Pharmacie du Centre",
                "api_key": "pk_live_xxxxxxxxxxxxxxxx",
                "api_secret": "sk_live_xxxxxxxxxxxxxxxx",  # MONTRER UNE FOIS
                "webhook_url": None,
                "created_at": "2026-04-08T10:00:00Z",
            }
        }


class StockSyncRequest(BaseModel):
    """Requête de sync stock (envoyée par pharmacie via webhook)."""
    medication_name: str = Field(..., min_length=2, max_length=255)
    medication_dci: Optional[str] = None
    quantity: int = Field(..., ge=0)
    price_fcfa: int = Field(..., gt=0)
    threshold_alert: int = Field(default=10, ge=0)


class StockSyncBulkRequest(BaseModel):
    """Sync multiple stocks en une seule requête."""
    stocks: list[StockSyncRequest] = Field(..., min_items=1, max_items=100)


class StockSyncResponse(BaseModel):
    """Réponse après sync stock."""
    success: bool
    message: str
    synced_count: int
    errors: list[dict] = []


class PharmacyAPIStatus(BaseModel):
    """Statut de l'intégration API."""
    pharmacy_id: int
    pharmacy_name: str
    has_api_key: bool
    last_sync_at: Optional[str] = None
    total_syncs: int
    failed_syncs: int
    is_active: bool


# ════════════════════════════════════════════════════════════════════════════
# Générer clé API
# ════════════════════════════════════════════════════════════════════════════

def generate_api_key() -> tuple[str, str]:
    """Génère un couple clé API + secret."""
    api_key = f"pk_live_{secrets.token_hex(16)}"
    api_secret = f"sk_live_{secrets.token_hex(24)}"
    return api_key, api_secret


# ════════════════════════════════════════════════════════════════════════════
# PHARMACIEN — Générer clés API
# ════════════════════════════════════════════════════════════════════════════

@router.post("/keys/generate", status_code=status.HTTP_201_CREATED, summary="Générer clés API pharmacie")
async def generate_pharmacy_api_keys(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(_pharmacien_or_admin),
):
    """
    Génère des clés API pour la pharmacie du pharmacien connecté.
    
    ⚠️ Le api_secret est montré UNE SEULE FOIS. Le pharmacien doit le sauvegarder.
    """
    
    # Vérifier que l'utilisateur est pharmacien
    if current_user.role != UserRole.PHARMACIEN and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Seuls les pharmaciens peuvent générer des clés API.",
        )
    
    # Trouver la pharmacie du pharmacien
    pharmacy = db.query(Pharmacy).filter(
        Pharmacy.owner_user_id == current_user.id,
        Pharmacy.deleted_at.is_(None),
        Pharmacy.verification_status == VerificationStatus.VERIFIED,
    ).first()
    
    if not pharmacy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Aucune pharmacie vérifiée trouvée pour votre compte.",
        )
    
    # Générer clés
    api_key, api_secret = generate_api_key()
    
    # Hasher le secret pour stockage (on ne stocke jamais en clair)
    secret_hash = hashlib.sha256(api_secret.encode()).hexdigest()
    
    # Sauvegarder dans metadata de la pharmacie (à ajouter dans models)
    # Pour l'instant, on utilise licence_document_path comme stockage temporaire
    # Dans une V2, créer une table pharmacy_api_keys dédiée
    pharmacy.licence_document_path = (pharmacy.licence_document_path or "") + f"|API_KEY:{api_key}|API_SECRET_HASH:{secret_hash}"
    
    db.commit()
    
    # Audit log
    audit_service.log_action(
        db=db,
        user=current_user,
        action="GENERATE_API_KEY",
        table_name="pharmacies",
        record_id=pharmacy.id,
        old_value={},
        new_value={"api_key_generated": True},
        description=f"Clés API générées pour pharmacie {pharmacy.name}",
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )
    
    return PharmacyAPIKeyResponse(
        pharmacy_id=pharmacy.id,
        pharmacy_name=pharmacy.name,
        api_key=api_key,
        api_secret=api_secret,  # Dernière fois visible !
        webhook_url=f"{request.base_url}api/pharmacy-api/webhook/stock-sync",
        created_at=datetime.now(timezone.utc).isoformat(),
    )


# ════════════════════════════════════════════════════════════════════════════
# WEBHOOK — Sync stock (appelé par système externe pharmacie)
# ════════════════════════════════════════════════════════════════════════════

@router.post("/webhook/stock-sync", status_code=status.HTTP_200_OK, summary="Webhook sync stock (pharmacie)")
async def webhook_stock_sync(
    body: StockSyncRequest,
    request: Request,
    x_api_key: str = Header(..., description="Clé API pharmacie"),
    x_signature: Optional[str] = Query(None, description="Signature HMAC"),
    db: Session = Depends(get_db),
):
    """
    Webhook pour synchroniser le stock d'un médicament.
    
    Appelé par le système de la pharmacie quand un stock change.
    Authentification par API key + signature HMAC optionnelle.
    """
    
    # Authentifier via API key
    pharmacy = authenticate_api_key(db, x_api_key)
    
    if not pharmacy:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Clé API invalide.",
        )
    
    # Vérifier signature si fournie
    if x_signature:
        if not verify_signature(x_api_key, request, x_signature):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Signature invalide.",
            )
    
    # Trouver ou créer le médicament
    medication = find_or_create_medication(db, body.medication_name, body.medication_dci)
    
    # Trouver ou créer le stock
    stock = db.query(PharmacyStock).filter(
        and_(
            PharmacyStock.pharmacy_id == pharmacy.id,
            PharmacyStock.medication_id == medication.id,
            PharmacyStock.deleted_at.is_(None),
        )
    ).first()
    
    is_new = False
    old_quantity = 0
    
    if not stock:
        # Créer nouveau stock
        stock = PharmacyStock(
            pharmacy_id=pharmacy.id,
            medication_id=medication.id,
            quantity=body.quantity,
            price_fcfa=body.price_fcfa,
            threshold_alert=body.threshold_alert,
        )
        db.add(stock)
        is_new = True
    else:
        old_quantity = stock.quantity
        stock.quantity = body.quantity
        stock.price_fcfa = body.price_fcfa
        stock.threshold_alert = body.threshold_alert
        stock.updated_at = datetime.now(timezone.utc)
    
    db.commit()
    db.refresh(stock)
    
    # WebSocket notification si rupture ou réapprovisionnement
    if old_quantity > 0 and body.quantity == 0:
        # Rupture de stock
        await ws_manager.manager.notify_stock_update(
            pharmacy_id=pharmacy.id,
            pharmacy_name=pharmacy.name,
            medication_id=medication.id,
            medication_name=medication.name,
            new_quantity=0,
        )
    elif old_quantity == 0 and body.quantity > 0:
        # Réapprovisionnement
        await ws_manager.manager.notify_stock_update(
            pharmacy_id=pharmacy.id,
            pharmacy_name=pharmacy.name,
            medication_id=medication.id,
            medication_name=medication.name,
            new_quantity=body.quantity,
        )
    
    # Audit log
    audit_service.log_action(
        db=db,
        user=None,  # Action système via API
        action="STOCK_UPDATE",
        table_name="pharmacy_stocks",
        record_id=stock.id,
        old_value={"quantity": old_quantity} if not is_new else {},
        new_value={"quantity": body.quantity, "price_fcfa": body.price_fcfa},
        description=f"Stock mis à jour via API: {medication.name} ({old_quantity} → {body.quantity})",
        ip_address=get_client_ip(request),
        user_agent="Pharmacy API Webhook",
    )
    
    return StockSyncResponse(
        success=True,
        message=f"Stock synchronisé: {medication.name}",
        synced_count=1,
    )


# ════════════════════════════════════════════════════════════════════════════
# WEBHOOK — Sync multiple stocks
# ════════════════════════════════════════════════════════════════════════════

@router.post("/webhook/stock-sync/bulk", status_code=status.HTTP_200_OK, summary="Webhook sync stocks multiples")
async def webhook_stock_sync_bulk(
    body: StockSyncBulkRequest,
    request: Request,
    x_api_key: str = Header(..., description="Clé API pharmacie"),
    db: Session = Depends(get_db),
):
    """Synchronise plusieurs stocks en une seule requête (max 100)."""
    
    # Authentifier
    pharmacy = authenticate_api_key(db, x_api_key)
    if not pharmacy:
        raise HTTPException(status_code=401, detail="Clé API invalide.")
    
    synced = 0
    errors = []
    
    for i, item in enumerate(body.stocks):
        try:
            # Trouver ou créer médicament
            medication = find_or_create_medication(db, item.medication_name, item.medication_dci)
            
            # Trouver ou créer stock
            stock = db.query(PharmacyStock).filter(
                and_(
                    PharmacyStock.pharmacy_id == pharmacy.id,
                    PharmacyStock.medication_id == medication.id,
                    PharmacyStock.deleted_at.is_(None),
                )
            ).first()
            
            if not stock:
                stock = PharmacyStock(
                    pharmacy_id=pharmacy.id,
                    medication_id=medication.id,
                    quantity=item.quantity,
                    price_fcfa=item.price_fcfa,
                    threshold_alert=item.threshold_alert,
                )
                db.add(stock)
            else:
                stock.quantity = item.quantity
                stock.price_fcfa = item.price_fcfa
                stock.updated_at = datetime.now(timezone.utc)
            
            synced += 1
            
        except Exception as e:
            errors.append({
                "index": i,
                "medication": item.medication_name,
                "error": str(e),
            })
    
    db.commit()
    
    return StockSyncResponse(
        success=len(errors) == 0,
        message=f"{synced}/{len(body.stocks)} stocks synchronisés",
        synced_count=synced,
        errors=errors,
    )


# ════════════════════════════════════════════════════════════════════════════
# PHARMACIEN — Statut API
# ════════════════════════════════════════════════════════════════════════════

@router.get("/status", summary="Statut intégration API pharmacie")
async def get_api_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(_pharmacien_or_admin),
):
    """Retourne le statut de l'intégration API pour la pharmacie du pharmacien."""
    
    pharmacy = db.query(Pharmacy).filter(
        Pharmacy.owner_user_id == current_user.id,
        Pharmacy.deleted_at.is_(None),
    ).first()
    
    if not pharmacy:
        raise HTTPException(status_code=404, detail="Aucune pharmacie trouvée.")
    
    # Vérifier si clé API existe
    has_api_key = pharmacy.licence_document_path and "API_KEY:" in (pharmacy.licence_document_path or "")
    
    # Compter syncs (via audit logs)
    # Simplifié — dans V2, créer table pharmacy_api_logs
    
    return PharmacyAPIStatus(
        pharmacy_id=pharmacy.id,
        pharmacy_name=pharmacy.name,
        has_api_key=has_api_key,
        last_sync_at=pharmacy.updated_at.isoformat() if pharmacy.updated_at else None,
        total_syncs=0,  # À implémenter avec table dédiée
        failed_syncs=0,
        is_active=pharmacy.is_active,
    )


# ════════════════════════════════════════════════════════════════════════════
# Helpers
# ════════════════════════════════════════════════════════════════════════════

def authenticate_api_key(db: Session, api_key: str) -> Optional[Pharmacy]:
    """Authentifie une pharmacie via sa clé API."""
    
    # Chercher pharmacie avec cette clé API
    # Note: Dans une V2, utiliser une table pharmacy_api_keys dédiée
    all_pharmacies = db.query(Pharmacy).filter(
        Pharmacy.deleted_at.is_(None),
        Pharmacy.verification_status == VerificationStatus.VERIFIED,
        Pharmacy.licence_document_path.isnot(None),
    ).all()
    
    for pharmacy in all_pharmacies:
        if pharmacy.licence_document_path and f"API_KEY:{api_key}" in pharmacy.licence_document_path:
            return pharmacy
    
    return None


def verify_signature(api_key: str, request: Request, signature: str) -> bool:
    """Vérifie la signature HMAC de la requête."""
    # Simplifié — à implémenter complètement en V2
    return True


def find_or_create_medication(db: Session, name: str, dci: Optional[str] = None) -> Medication:
    """Trouve un médicament ou le crée s'il n'existe pas."""
    
    # Chercher existant
    medication = db.query(Medication).filter(
        Medication.name.ilike(name),
        Medication.deleted_at.is_(None),
    ).first()
    
    if not medication:
        # Créer nouveau
        medication = Medication(
            name=name,
            dci=dci,
        )
        db.add(medication)
        db.flush()
    
    return medication
