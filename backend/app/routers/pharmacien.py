# ============================================================
# PharmaGeo CM — Router : Espace Pharmacien
# Fichier    : backend/app/routers/pharmacien.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Description: Dashboard stats, profil pharmacie, gestion stocks,
#              alertes, import CSV — tout l'espace partenaire
# Préfixe    : /pharmacien
# ============================================================

from __future__ import annotations

import csv
import io
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.models import (
    Medication,
    Pharmacy,
    PharmacyStock,
    SearchLog,
    StockAlert,
    VerificationStatus,
)
from app.models.models import User, UserRole
from app.services import audit_service
from app.utils.rate_limiter import get_client_ip, get_current_user, get_user_agent, role_required

router = APIRouter(prefix="/pharmacien", tags=["Pharmacien"])

_pharmacien_only    = role_required(UserRole.PHARMACIEN)
_pharmacien_or_admin = role_required(UserRole.PHARMACIEN, UserRole.ADMIN, UserRole.SUPER_ADMIN)


# ════════════════════════════════════════════════════════════════════════════
# Helpers
# ════════════════════════════════════════════════════════════════════════════

def _get_my_pharmacy(db: Session, user: User) -> Pharmacy:
    """Retourne la pharmacie du pharmacien connecté ou lève 404."""
    pharmacy = db.query(Pharmacy).filter(
        Pharmacy.owner_user_id == user.id,
        Pharmacy.deleted_at.is_(None),
    ).first()
    if not pharmacy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Aucune pharmacie associée à votre compte.",
        )
    return pharmacy


# ════════════════════════════════════════════════════════════════════════════
# GET /pharmacien/dashboard/stats
# ════════════════════════════════════════════════════════════════════════════

@router.get("/dashboard/stats", summary="Statistiques du dashboard pharmacien")
async def get_dashboard_stats(
    db:   Session = Depends(get_db),
    user: User    = Depends(_pharmacien_only),
):
    """
    Retourne les KPIs du dashboard pharmacien :
    - Nombre total de médicaments en stock
    - Nombre en rupture
    - Nombre d'alertes non lues
    - Dernière mise à jour du stock
    - Statut de vérification de la pharmacie
    - Top 5 médicaments les plus recherchés
    """
    pharmacy = db.query(Pharmacy).filter(
        Pharmacy.owner_user_id == user.id,
        Pharmacy.deleted_at.is_(None),
    ).first()

    # Pharmacie pas encore créée → réponse vide cohérente
    if not pharmacy:
        return {
            "success": True,
            "data": {
                "total_stocks":   0,
                "out_of_stock":   0,
                "unread_alerts":  0,
                "last_update":    None,
                "is_verified":    False,
                "verification_status": "none",
                "top_searched":   [],
            },
            "message": "Aucune pharmacie trouvée. Inscrivez votre pharmacie.",
        }

    # Stocks actifs
    stocks = db.query(PharmacyStock).filter(
        PharmacyStock.pharmacy_id == pharmacy.id,
        PharmacyStock.deleted_at.is_(None),
    ).all()

    total_stocks  = len(stocks)
    out_of_stock  = sum(1 for s in stocks if s.quantity == 0)

    # Dernière mise à jour
    last_update = None
    if stocks:
        latest = max(s.updated_at for s in stocks)
        last_update = latest.isoformat()

    # Alertes non lues
    unread_alerts = db.query(func.count(StockAlert.id)).filter(
        StockAlert.pharmacy_id == pharmacy.id,
        StockAlert.is_read     == False,    # noqa: E712
    ).scalar() or 0

    # Top 5 médicaments les plus recherchés (search_logs)
    top_searched_rows = (
        db.query(SearchLog.medication_query, func.count(SearchLog.id).label("cnt"))
        .filter(SearchLog.medication_query.isnot(None))
        .group_by(SearchLog.medication_query)
        .order_by(func.count(SearchLog.id).desc())
        .limit(5)
        .all()
    )
    top_searched = [{"name": r.medication_query, "count": r.cnt} for r in top_searched_rows]

    return {
        "success": True,
        "data": {
            "total_stocks":          total_stocks,
            "out_of_stock":          out_of_stock,
            "unread_alerts":         unread_alerts,
            "last_update":           last_update,
            "is_verified":           pharmacy.verification_status == VerificationStatus.VERIFIED,
            "verification_status":   pharmacy.verification_status.value,
            "reliability_score":     float(pharmacy.reliability_score),
            "top_searched":          top_searched,
            "pharmacy_id":           pharmacy.id,
            "pharmacy_name":         pharmacy.name,
        },
        "message": "Statistiques chargées",
    }


# ════════════════════════════════════════════════════════════════════════════
# GET /pharmacien/my-pharmacy — profil complet de la pharmacie
# ════════════════════════════════════════════════════════════════════════════

@router.get("/my-pharmacy", summary="Profil complet de ma pharmacie")
async def get_my_pharmacy(
    db:   Session = Depends(get_db),
    user: User    = Depends(_pharmacien_only),
):
    pharmacy = db.query(Pharmacy).filter(
        Pharmacy.owner_user_id == user.id,
        Pharmacy.deleted_at.is_(None),
    ).first()

    if not pharmacy:
        return {
            "success": True,
            "data":    None,
            "message": "Aucune pharmacie trouvée.",
        }

    return {
        "success": True,
        "data": {
            "id":                  pharmacy.id,
            "name":                pharmacy.name,
            "address":             pharmacy.address,
            "latitude":            float(pharmacy.latitude),
            "longitude":           float(pharmacy.longitude),
            "phone":               pharmacy.phone,
            "whatsapp_number":     pharmacy.whatsapp_number,
            "is_active":           pharmacy.is_active,
            "verification_status": pharmacy.verification_status.value,
            "verified_at":         pharmacy.verified_at.isoformat() if pharmacy.verified_at else None,
            "reliability_score":   float(pharmacy.reliability_score),
            "report_count":        pharmacy.report_count,
            "licence_document_path": pharmacy.licence_document_path,
            "created_at":          pharmacy.created_at.isoformat(),
        },
        "message": "Pharmacie chargée",
    }


# ════════════════════════════════════════════════════════════════════════════
# PUT /pharmacien/my-pharmacy — mise à jour profil pharmacie
# ════════════════════════════════════════════════════════════════════════════

class PharmacyUpdateRequest(BaseModel):
    name:            Optional[str] = None
    address:         Optional[str] = None
    phone:           Optional[str] = None
    whatsapp_number: Optional[str] = None


@router.put("/my-pharmacy", summary="Mettre à jour le profil de ma pharmacie")
async def update_my_pharmacy(
    body:    PharmacyUpdateRequest,
    request: Request,
    db:      Session = Depends(get_db),
    user:    User    = Depends(_pharmacien_only),
):
    pharmacy = _get_my_pharmacy(db, user)
    old = {
        "name": pharmacy.name,
        "address": pharmacy.address,
        "phone": pharmacy.phone,
        "whatsapp_number": pharmacy.whatsapp_number,
    }
    if body.name:            pharmacy.name            = body.name
    if body.address:         pharmacy.address         = body.address
    if body.phone:           pharmacy.phone           = body.phone
    if body.whatsapp_number: pharmacy.whatsapp_number = body.whatsapp_number
    pharmacy.updated_at = datetime.now(timezone.utc)

    audit_service.log_action(
        db=db, user=user, action="UPDATE", table_name="pharmacies",
        record_id=pharmacy.id, old_value=old,
        new_value={"name": pharmacy.name, "address": pharmacy.address},
        description=f"Mise à jour profil pharmacie {pharmacy.name}",
        ip_address=get_client_ip(request), user_agent=get_user_agent(request),
    )
    db.commit()
    return {"success": True, "data": {}, "message": "Profil mis à jour."}


# ════════════════════════════════════════════════════════════════════════════
# POST /pharmacien/upload-licence
# ════════════════════════════════════════════════════════════════════════════

@router.post("/upload-licence", summary="Uploader le document de licence")
async def upload_licence(
    request: Request,
    file:    UploadFile = File(...),
    db:      Session    = Depends(get_db),
    user:    User       = Depends(_pharmacien_only),
):
    import os, uuid
    pharmacy = _get_my_pharmacy(db, user)

    allowed_types = ["application/pdf", "image/jpeg", "image/png"]
    if file.content_type not in allowed_types:
        raise HTTPException(400, "Format non accepté. Utilisez PDF, JPEG ou PNG.")

    content = await file.read()
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(400, "Fichier trop volumineux (max 5 MB).")

    upload_dir = os.path.join("uploads", "licences")
    os.makedirs(upload_dir, exist_ok=True)
    filename  = f"{uuid.uuid4().hex}_{file.filename}"
    filepath  = os.path.join(upload_dir, filename)
    with open(filepath, "wb") as f:
        f.write(content)

    pharmacy.licence_document_path = f"uploads/licences/{filename}"
    pharmacy.updated_at             = datetime.now(timezone.utc)

    audit_service.log_action(
        db=db, user=user, action="UPLOAD_LICENCE", table_name="pharmacies",
        record_id=pharmacy.id,
        new_value={"licence_path": pharmacy.licence_document_path},
        description=f"Upload licence pour {pharmacy.name}",
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"success": True, "data": {"path": pharmacy.licence_document_path}, "message": "Document uploadé."}


# ════════════════════════════════════════════════════════════════════════════
# GET /pharmacien/stocks — liste des stocks
# ════════════════════════════════════════════════════════════════════════════

@router.get("/stocks", summary="Mes stocks de médicaments")
async def get_my_stocks(
    page:   int            = Query(1, ge=1),
    limit:  int            = Query(20, ge=1, le=100),
    search: Optional[str]  = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    db:     Session        = Depends(get_db),
    user:   User           = Depends(_pharmacien_only),
):
    pharmacy = _get_my_pharmacy(db, user)

    query = (
        db.query(PharmacyStock, Medication)
        .join(Medication, PharmacyStock.medication_id == Medication.id)
        .filter(
            PharmacyStock.pharmacy_id == pharmacy.id,
            PharmacyStock.deleted_at.is_(None),
            Medication.deleted_at.is_(None),
        )
    )
    if search:
        query = query.filter(Medication.name.ilike(f"%{search}%"))
    if status_filter == "out_of_stock":
        query = query.filter(PharmacyStock.quantity == 0)
    elif status_filter == "in_stock":
        query = query.filter(PharmacyStock.quantity > 0)

    total   = query.count()
    results = query.order_by(Medication.name).offset((page - 1) * limit).limit(limit).all()

    stocks = [
        {
            "id":               s.id,
            "medication_id":    m.id,
            "medication_name":  m.name,
            "dci":              m.dci,
            "category":         m.category,
            "quantity":         s.quantity,
            "price_fcfa":       s.price_fcfa,
            "threshold_alert":  s.threshold_alert,
            "is_low_stock":     s.is_low_stock,
            "is_out_of_stock":  s.is_out_of_stock,
            "updated_at":       s.updated_at.isoformat(),
        }
        for s, m in results
    ]

    return {
        "success": True,
        "data": stocks,
        "total": total,
        "page":  page,
        "pages": max(1, -(-total // limit)),
        "message": f"{total} médicament(s) dans votre inventaire",
    }


# ════════════════════════════════════════════════════════════════════════════
# PUT /pharmacien/stocks/bulk — mise à jour multiple de stocks
# ════════════════════════════════════════════════════════════════════════════

class StockUpdateItem(BaseModel):
    medication_id: int
    quantity:      int = Field(..., ge=0)
    price_fcfa:    int = Field(..., gt=0)


class BulkStockUpdateRequest(BaseModel):
    stocks: list[StockUpdateItem] = Field(..., min_length=1, max_length=200)


@router.put("/stocks/bulk", summary="Mettre à jour plusieurs stocks simultanément")
async def bulk_update_stocks(
    body:    BulkStockUpdateRequest,
    request: Request,
    db:      Session = Depends(get_db),
    user:    User    = Depends(_pharmacien_only),
):
    pharmacy = _get_my_pharmacy(db, user)
    if pharmacy.verification_status != VerificationStatus.VERIFIED:
        raise HTTPException(403, "Votre pharmacie doit être vérifiée pour modifier les stocks.")

    updated = 0
    errors  = []
    now     = datetime.now(timezone.utc)

    for item in body.stocks:
        try:
            stock = db.query(PharmacyStock).filter(
                PharmacyStock.pharmacy_id   == pharmacy.id,
                PharmacyStock.medication_id == item.medication_id,
                PharmacyStock.deleted_at.is_(None),
            ).first()

            if not stock:
                # Créer si absent
                med = db.query(Medication).filter(
                    Medication.id == item.medication_id,
                    Medication.deleted_at.is_(None),
                ).first()
                if not med:
                    errors.append({"medication_id": item.medication_id, "error": "Médicament introuvable"})
                    continue
                stock = PharmacyStock(
                    pharmacy_id=pharmacy.id, medication_id=item.medication_id,
                    quantity=item.quantity, price_fcfa=item.price_fcfa,
                )
                db.add(stock)
            else:
                stock.quantity   = item.quantity
                stock.price_fcfa = item.price_fcfa
                stock.updated_at = now

            updated += 1
        except Exception as e:
            errors.append({"medication_id": item.medication_id, "error": str(e)})

    db.flush()
    audit_service.log_action(
        db=db, user=user, action="STOCK_UPDATE", table_name="pharmacy_stocks",
        record_id=pharmacy.id,
        new_value={"updated_count": updated, "error_count": len(errors)},
        description=f"Mise à jour bulk : {updated} stock(s) — pharmacie {pharmacy.name}",
        ip_address=get_client_ip(request),
    )
    db.commit()

    return {
        "success": len(errors) == 0,
        "data":    {"updated": updated, "errors": errors},
        "message": f"{updated} stock(s) mis à jour — {len(errors)} erreur(s)",
    }


# ════════════════════════════════════════════════════════════════════════════
# POST /pharmacien/stocks/import-csv
# ════════════════════════════════════════════════════════════════════════════

@router.post("/stocks/import-csv", summary="Importer les stocks depuis un fichier CSV")
async def import_stocks_csv(
    request: Request,
    file:    UploadFile = File(...),
    db:      Session    = Depends(get_db),
    user:    User       = Depends(_pharmacien_only),
):
    """
    Format CSV attendu (séparateur ; ou ,) :
    medication_name;quantity;price_fcfa
    Paracétamol 500mg;150;320
    Amoxicilline 500mg;80;750
    """
    pharmacy = _get_my_pharmacy(db, user)
    if pharmacy.verification_status != VerificationStatus.VERIFIED:
        raise HTTPException(403, "Votre pharmacie doit être vérifiée pour importer des stocks.")

    if not file.filename.endswith(".csv"):
        raise HTTPException(400, "Seuls les fichiers .csv sont acceptés.")

    content = await file.read()
    if len(content) > 2 * 1024 * 1024:  # 2 MB max
        raise HTTPException(400, "Fichier trop volumineux (max 2 MB).")

    try:
        text     = content.decode("utf-8-sig")  # gère le BOM Excel
        dialect  = csv.Sniffer().sniff(text[:1024], delimiters=";,")
        reader   = csv.DictReader(io.StringIO(text), dialect=dialect)
    except Exception:
        raise HTTPException(400, "Fichier CSV invalide ou illisible.")

    imported = 0
    errors   = []
    now      = datetime.now(timezone.utc)

    for i, row in enumerate(reader, start=2):
        try:
            name      = row.get("medication_name", "").strip()
            quantity  = int(row.get("quantity", 0))
            price     = int(row.get("price_fcfa", 0))

            if not name or quantity < 0 or price <= 0:
                errors.append({"ligne": i, "error": "Données invalides"})
                continue

            # Trouver ou créer le médicament
            med = db.query(Medication).filter(
                Medication.name.ilike(name),
                Medication.deleted_at.is_(None),
            ).first()
            if not med:
                med = Medication(name=name)
                db.add(med)
                db.flush()

            # Trouver ou créer le stock
            stock = db.query(PharmacyStock).filter(
                PharmacyStock.pharmacy_id   == pharmacy.id,
                PharmacyStock.medication_id == med.id,
                PharmacyStock.deleted_at.is_(None),
            ).first()
            if not stock:
                stock = PharmacyStock(
                    pharmacy_id=pharmacy.id, medication_id=med.id,
                    quantity=quantity, price_fcfa=price,
                )
                db.add(stock)
            else:
                stock.quantity   = quantity
                stock.price_fcfa = price
                stock.updated_at = now

            imported += 1
        except Exception as e:
            errors.append({"ligne": i, "error": str(e)})

    db.flush()
    audit_service.log_action(
        db=db, user=user, action="IMPORT_CSV", table_name="pharmacy_stocks",
        record_id=pharmacy.id,
        new_value={"imported": imported, "errors": len(errors)},
        description=f"Import CSV : {imported} ligne(s) — pharmacie {pharmacy.name}",
        ip_address=get_client_ip(request),
    )
    db.commit()

    return {
        "success": True,
        "data":    {"imported": imported, "errors": errors},
        "message": f"{imported} stock(s) importé(s) — {len(errors)} erreur(s)",
    }


# ════════════════════════════════════════════════════════════════════════════
# GET /pharmacien/alerts — alertes de stock
# ════════════════════════════════════════════════════════════════════════════

@router.get("/alerts", summary="Mes alertes de stock")
async def get_my_alerts(
    page:      int  = Query(1, ge=1),
    limit:     int  = Query(20, ge=1, le=100),
    unread_only: bool = False,
    db:        Session = Depends(get_db),
    user:      User    = Depends(_pharmacien_only),
):
    pharmacy = _get_my_pharmacy(db, user)

    query = db.query(StockAlert, Medication).join(
        Medication, StockAlert.medication_id == Medication.id
    ).filter(StockAlert.pharmacy_id == pharmacy.id)

    if unread_only:
        query = query.filter(StockAlert.is_read == False)  # noqa: E712

    total   = query.count()
    results = query.order_by(StockAlert.created_at.desc()).offset((page - 1) * limit).limit(limit).all()

    alerts = [
        {
            "id":              a.id,
            "medication_id":   m.id,
            "medication_name": m.name,
            "alert_type":      a.alert_type.value,
            "message":         a.message,
            "is_read":         a.is_read,
            "created_at":      a.created_at.isoformat(),
        }
        for a, m in results
    ]

    return {
        "success": True,
        "data":    alerts,
        "total":   total,
        "page":    page,
        "pages":   max(1, -(-total // limit)),
        "message": f"{total} alerte(s)",
    }


# ════════════════════════════════════════════════════════════════════════════
# PATCH /pharmacien/alerts/{alert_id}/read — marquer comme lu
# ════════════════════════════════════════════════════════════════════════════

@router.patch("/alerts/{alert_id}/read", summary="Marquer une alerte comme lue")
async def mark_alert_read(
    alert_id: int,
    db:   Session = Depends(get_db),
    user: User    = Depends(_pharmacien_only),
):
    pharmacy = _get_my_pharmacy(db, user)
    alert = db.query(StockAlert).filter(
        StockAlert.id          == alert_id,
        StockAlert.pharmacy_id == pharmacy.id,
    ).first()
    if not alert:
        raise HTTPException(404, "Alerte introuvable.")
    alert.is_read = True
    db.commit()
    return {"success": True, "data": {}, "message": "Alerte marquée comme lue."}


# ════════════════════════════════════════════════════════════════════════════
# PATCH /pharmacien/stocks/{stock_id} — mise à jour unitaire d'un stock
# Appelé par stocks.component.ts pour les mises à jour rapides inline
# ════════════════════════════════════════════════════════════════════════════

class StockPatchBody(BaseModel):
    quantity:   Optional[int] = Field(None, ge=0, description="Nouvelle quantité")
    price_fcfa: Optional[int] = Field(None, ge=0, description="Nouveau prix en FCFA")


@router.patch("/stocks/{stock_id}", summary="Mettre à jour un stock unitairement")
async def patch_stock(
    stock_id: int,
    body:     StockPatchBody,
    request:  Request,
    db:       Session = Depends(get_db),
    user:     User    = Depends(_pharmacien_only),
):
    """
    Met à jour la quantité et/ou le prix d'un stock précis.
    Le stock doit appartenir à la pharmacie du pharmacien connecté.
    RÈGLE 3 : Toute modification est auditée.
    """
    pharmacy = _get_my_pharmacy(db, user)
    if pharmacy.verification_status != VerificationStatus.VERIFIED:
        raise HTTPException(403, "Votre pharmacie doit être vérifiée pour modifier les stocks.")

    stock = db.query(PharmacyStock).filter(
        PharmacyStock.id          == stock_id,
        PharmacyStock.pharmacy_id == pharmacy.id,
        PharmacyStock.deleted_at.is_(None),
    ).first()
    if not stock:
        raise HTTPException(404, "Stock introuvable.")

    old_qty   = stock.quantity
    old_price = stock.price_fcfa

    if body.quantity is not None:
        stock.quantity   = body.quantity
    if body.price_fcfa is not None:
        stock.price_fcfa = body.price_fcfa
    stock.updated_at = datetime.now(timezone.utc)

    audit_service.log_action(
        db=db, user=user, action="STOCK_UPDATE", table_name="pharmacy_stocks",
        record_id=stock.id,
        old_value={"quantity": old_qty, "price_fcfa": old_price},
        new_value={"quantity": stock.quantity, "price_fcfa": stock.price_fcfa},
        description=f"Mise à jour unitaire stock #{stock_id} — pharmacie {pharmacy.name}",
        ip_address=get_client_ip(request),
    )
    db.commit()

    return {
        "success": True,
        "data": {
            "id":         stock.id,
            "quantity":   stock.quantity,
            "price_fcfa": stock.price_fcfa,
            "updated_at": stock.updated_at.isoformat(),
        },
        "message": "Stock mis à jour.",
    }
