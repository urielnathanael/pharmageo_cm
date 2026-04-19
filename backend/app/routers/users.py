# ============================================================
# PharmaGeo CM — Router : gestion des utilisateurs
# Fichier    : backend/app/routers/users.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Description: CRUD + blacklist + exports — RBAC ADMIN/SUPER_ADMIN
# ============================================================


from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import Response
from passlib.context import CryptContext
from pydantic import BaseModel, EmailStr, field_validator
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.models import User, UserRole
from app.services import user_management_service as svc
from app.utils.rate_limiter import (
    get_client_ip, get_user_agent, role_required,
)

router = APIRouter(prefix="/users", tags=["Users"])

_admin_or_super = role_required(UserRole.ADMIN, UserRole.SUPER_ADMIN)

pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ════════════════════════════════════════════════════════════════════════════
# Schémas Pydantic
# ════════════════════════════════════════════════════════════════════════════

class UserCreateRequest(BaseModel):
    email:      EmailStr
    password:   str
    first_name: str
    last_name:  str
    phone:      Optional[str] = None
    role:       UserRole      = UserRole.PATIENT

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Le mot de passe doit contenir au moins 8 caractères.")
        return v


class UserUpdateRequest(BaseModel):
    first_name: Optional[str] = None
    last_name:  Optional[str] = None
    phone:      Optional[str] = None
    avatar_url: Optional[str] = None


class ReasonRequest(BaseModel):
    reason: str

    @field_validator("reason")
    @classmethod
    def reason_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Le motif est obligatoire.")
        return v.strip()


class UserResponse(BaseModel):
    id:               int
    email:            str
    first_name:       str
    last_name:        str
    phone:            Optional[str]
    role:             str
    is_active:        bool
    is_blacklisted:   bool
    is_verified:      bool
    blacklist_reason: Optional[str]
    last_login_at:    Optional[datetime]
    login_count:      int
    created_at:       datetime

    model_config = {"from_attributes": True}

    @classmethod
    def from_user(cls, u: User) -> "UserResponse":
        return cls(
            id               = u.id,
            email            = u.email,
            first_name       = u.first_name,
            last_name        = u.last_name,
            phone            = u.phone,
            role             = u.role.value,
            is_active        = u.is_active,
            is_blacklisted   = u.is_blacklisted,
            is_verified      = u.is_verified,
            blacklist_reason = u.blacklist_reason,
            last_login_at    = u.last_login_at,
            login_count      = u.login_count,
            created_at       = u.created_at,
        )


def _handle(e: Exception) -> None:
    if isinstance(e, PermissionError):
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail=str(e))
    if isinstance(e, ValueError):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail=str(e))
    raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


# ════════════════════════════════════════════════════════════════════════════
# Exports (AVANT /{user_id} pour éviter les conflits de routing)
# ════════════════════════════════════════════════════════════════════════════

@router.get("/export/pdf")
async def export_pdf(
    role: Optional[UserRole] = None, is_active: Optional[bool] = None,
    is_blacklisted: Optional[bool] = None,
    db: Session = Depends(get_db), actor: User = Depends(_admin_or_super),
):
    filters   = {"role": role, "is_active": is_active, "is_blacklisted": is_blacklisted}
    pdf_bytes = svc.export_users_pdf(db=db, actor=actor, filters=filters)
    filename  = f"pharmageo_users_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf"
    return Response(pdf_bytes, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{filename}"'})


@router.get("/export/excel")
async def export_excel(
    role: Optional[UserRole] = None, is_active: Optional[bool] = None,
    is_blacklisted: Optional[bool] = None,
    db: Session = Depends(get_db), actor: User = Depends(_admin_or_super),
):
    filters    = {"role": role, "is_active": is_active, "is_blacklisted": is_blacklisted}
    xlsx_bytes = svc.export_users_excel(db=db, actor=actor, filters=filters)
    filename   = f"pharmageo_users_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"
    return Response(xlsx_bytes,
                    media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f'attachment; filename="{filename}"'})


@router.get("/export/csv")
async def export_csv(
    role: Optional[UserRole] = None, is_active: Optional[bool] = None,
    is_blacklisted: Optional[bool] = None,
    db: Session = Depends(get_db), actor: User = Depends(_admin_or_super),
):
    filters   = {"role": role, "is_active": is_active, "is_blacklisted": is_blacklisted}
    csv_bytes = svc.export_users_csv(db=db, filters=filters)
    filename  = f"pharmageo_users_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
    return Response(csv_bytes, media_type="text/csv; charset=utf-8-sig",
                    headers={"Content-Disposition": f'attachment; filename="{filename}"'})


# ════════════════════════════════════════════════════════════════════════════
# Recherche
# ════════════════════════════════════════════════════════════════════════════

@router.get("/search")
async def search_users(
    q: Optional[str] = None, role: Optional[UserRole] = None,
    is_active: Optional[bool] = None, is_blacklisted: Optional[bool] = None,
    date_from: Optional[datetime] = None, date_to: Optional[datetime] = None,
    page: int = Query(1, ge=1), limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db), actor: User = Depends(_admin_or_super),
):
    result = svc.search_users(db=db, q=q, role=role, is_active=is_active,
                              is_blacklisted=is_blacklisted,
                              date_from=date_from, date_to=date_to,
                              page=page, limit=limit)
    return {**result, "users": [UserResponse.from_user(u) for u in result["users"]]}


# ════════════════════════════════════════════════════════════════════════════
# CRUD de base
# ════════════════════════════════════════════════════════════════════════════

@router.get("")
async def list_users(
    page: int = Query(1, ge=1), limit: int = Query(20, ge=1, le=100),
    role: Optional[UserRole] = None, is_active: Optional[bool] = None,
    is_blacklisted: Optional[bool] = None, search: Optional[str] = None,
    db: Session = Depends(get_db), actor: User = Depends(_admin_or_super),
):
    result = svc.search_users(db=db, q=search, role=role,
                              is_active=is_active, is_blacklisted=is_blacklisted,
                              page=page, limit=limit)
    return {**result, "users": [UserResponse.from_user(u) for u in result["users"]]}


@router.post("", status_code=201)
async def create_user(
    body: UserCreateRequest, request: Request,
    db: Session = Depends(get_db), actor: User = Depends(_admin_or_super),
):
    try:
        user = svc.create_user(
            db=db, actor=actor, email=body.email,
            password_hash=pwd_ctx.hash(body.password),
            first_name=body.first_name, last_name=body.last_name,
            phone=body.phone, role=body.role,
            ip_address=get_client_ip(request), user_agent=get_user_agent(request),
        )
        return UserResponse.from_user(user)
    except Exception as e:
        _handle(e)


@router.get("/{user_id}")
async def get_user(
    user_id: int,
    db: Session = Depends(get_db), actor: User = Depends(_admin_or_super),
):
    user = db.query(User).filter(User.id == user_id, User.deleted_at == None).first()  # noqa
    if not user:
        raise HTTPException(404, "Utilisateur introuvable.")
    return UserResponse.from_user(user)


@router.put("/{user_id}")
async def update_user(
    user_id: int, body: UserUpdateRequest, request: Request,
    db: Session = Depends(get_db), actor: User = Depends(_admin_or_super),
):
    try:
        user = svc.update_user(
            db=db, actor=actor, target_id=user_id,
            first_name=body.first_name, last_name=body.last_name,
            phone=body.phone, avatar_url=body.avatar_url,
            ip_address=get_client_ip(request), user_agent=get_user_agent(request),
        )
        return UserResponse.from_user(user)
    except Exception as e:
        _handle(e)


# ════════════════════════════════════════════════════════════════════════════
# Actions sur un compte
# ════════════════════════════════════════════════════════════════════════════

@router.post("/{user_id}/activate")
async def activate_user(
    user_id: int, request: Request,
    db: Session = Depends(get_db), actor: User = Depends(_admin_or_super),
):
    try:
        user = svc.activate_user(db=db, actor=actor, target_id=user_id,
                                  ip_address=get_client_ip(request),
                                  user_agent=get_user_agent(request))
        return {"message": f"Compte {user.email} réactivé.", "user": UserResponse.from_user(user)}
    except Exception as e:
        _handle(e)


@router.post("/{user_id}/deactivate")
async def deactivate_user(
    user_id: int, body: ReasonRequest, request: Request,
    db: Session = Depends(get_db), actor: User = Depends(_admin_or_super),
):
    try:
        user = svc.deactivate_user(db=db, actor=actor, target_id=user_id,
                                    reason=body.reason,
                                    ip_address=get_client_ip(request),
                                    user_agent=get_user_agent(request))
        return {"message": f"Compte {user.email} désactivé.", "user": UserResponse.from_user(user)}
    except Exception as e:
        _handle(e)


@router.post("/{user_id}/blacklist")
async def blacklist_user(
    user_id: int, body: ReasonRequest, request: Request,
    db: Session = Depends(get_db), actor: User = Depends(_admin_or_super),
):
    try:
        user = svc.blacklist_user(db=db, actor=actor, target_id=user_id,
                                   reason=body.reason,
                                   ip_address=get_client_ip(request),
                                   user_agent=get_user_agent(request))
        return {"message": f"Compte {user.email} blacklisté.", "user": UserResponse.from_user(user)}
    except Exception as e:
        _handle(e)


@router.post("/{user_id}/unblacklist")
async def unblacklist_user(
    user_id: int, request: Request,
    db: Session = Depends(get_db), actor: User = Depends(_admin_or_super),
):
    try:
        user = svc.unblacklist_user(db=db, actor=actor, target_id=user_id,
                                     ip_address=get_client_ip(request),
                                     user_agent=get_user_agent(request))
        return {"message": f"Compte {user.email} retiré de la liste noire.",
                "user": UserResponse.from_user(user)}
    except Exception as e:
        _handle(e)


@router.get("/{user_id}/history")
async def get_user_history(
    user_id: int,
    page: int = Query(1, ge=1), limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db), actor: User = Depends(_admin_or_super),
):
    return svc.get_user_history(db=db, target_id=user_id, page=page, limit=limit)


@router.post("/{user_id}/reset-password-admin")
async def admin_reset_password(
    user_id: int, request: Request,
    db: Session = Depends(get_db), actor: User = Depends(_admin_or_super),
):
    try:
        svc.admin_reset_password(db=db, actor=actor, target_id=user_id,
                                  ip_address=get_client_ip(request),
                                  user_agent=get_user_agent(request))
        return {"message": "Token de réinitialisation généré et envoyé à l'utilisateur."}
    except Exception as e:
        _handle(e)
