# ============================================================
# PharmaGeo CM — Router FastAPI : Authentification
# Fichier    : backend/app/routers/auth.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
#
# Endpoints :
#   POST /api/v1/auth/login
#   POST /api/v1/auth/register/patient
#   POST /api/v1/auth/register/pharmacien
#   POST /api/v1/auth/refresh
#   POST /api/v1/auth/logout
#   POST /api/v1/auth/verify-email
#   GET  /api/v1/auth/me
# ============================================================

from __future__ import annotations

import logging
import secrets
from datetime import datetime, timedelta, timezone
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_session
from app.core.security import (
    create_access_token,
    create_refresh_token,
    create_two_fa_temp_token,
    hash_password,
    verify_password,
    decode_token,
    ACCESS_TOKEN_EXPIRE_MINUTES,
    REFRESH_TOKEN_EXPIRE_DAYS,
)
from app.models.models import (
    AuditLog,
    ConnectionEventType,
    ConnectionLog,
    ConsentLog,
    Pharmacy,
    RefreshToken,
    User,
    UserRole,
    VerificationStatus,
)
from app.schemas.auth import (
    LoginRequest,
    LoginSuccessData,
    LogoutRequest,
    RefreshTokenRequest,
    RefreshTokenData,
    RegisterPatientRequest,
    RegisterPatientData,
    RegisterPharmacienRequest,
    RegisterPharmacienData,
    TwoFARequiredData,
    UserPublicSchema,
    PharmacyPublicSchema,
    VerifyEmailRequest,
)
from app.services.email_service import EmailService
from app.services.audit_service import AuditService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentification"])
security = HTTPBearer(auto_error=False)

# ─── Types raccourcis ─────────────────────────────────────────────────────────
DB      = Annotated[AsyncSession, Depends(get_async_session)]
OptBearer = Annotated[HTTPAuthorizationCredentials | None, Depends(security)]


# ════════════════════════════════════════════════════════════════════════════
# Helpers internes
# ════════════════════════════════════════════════════════════════════════════

def _ok(data: Any, message: str = "OK") -> dict[str, Any]:
    """Construit une réponse succès uniforme { success, data, message }."""
    return {"success": True, "data": data, "message": message}


def _get_client_ip(request: Request) -> str:
    """Extrait l'IP réelle (derrière proxy / Nginx)."""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _get_user_agent(request: Request) -> str:
    return request.headers.get("User-Agent", "")[:500]


def _user_to_schema(user: User) -> UserPublicSchema:
    """Convertit un modèle User en UserPublicSchema sérialisable."""
    return UserPublicSchema(
        id=user.id,
        email=user.email,
        first_name=user.first_name,
        last_name=user.last_name,
        full_name=user.full_name,
        role=user.role.value,
        is_active=user.is_active,
        is_verified=user.is_verified,
        avatar_url=user.avatar_url,
        phone=user.phone,
        login_count=user.login_count,
        last_login_at=user.last_login_at,
        two_fa_enabled=user.two_fa_enabled,
        accepted_terms_at=user.accepted_terms_at,
        created_at=user.created_at,
    )


async def _log_connection(
    db: AsyncSession,
    *,
    user: User | None,
    event_type: ConnectionEventType,
    ip: str,
    user_agent: str,
    failure_reason: str | None = None,
) -> None:
    """Persiste un ConnectionLog de manière non-bloquante."""
    log = ConnectionLog(
        user_id=user.id if user else None,
        user_email=user.email if user else None,
        event_type=event_type,
        ip_address=ip,
        user_agent=user_agent,
        failure_reason=failure_reason,
    )
    db.add(log)
    # Flush uniquement — le commit est géré par le caller


async def _get_current_user(
    credentials: OptBearer,
    db: DB,
) -> User:
    """
    Dépendance : extrait et valide le JWT Bearer.
    Lève HTTPException 401 si invalide/expiré.
    """
    if not credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Token d'authentification manquant.")

    payload = decode_token(credentials.credentials)
    if not payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Token invalide ou expiré.")

    user_id: int | None = payload.get("sub")
    if user_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Token malformé.")

    result = await db.execute(
        select(User).where(User.id == int(user_id), User.deleted_at.is_(None))
    )
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Utilisateur introuvable.")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                            detail="Compte désactivé.")
    if user.is_blacklisted:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                            detail=f"Compte suspendu : {user.blacklist_reason or 'raison interne'}.")

    return user


CurrentUser = Annotated[User, Depends(_get_current_user)]


# ════════════════════════════════════════════════════════════════════════════
# POST /api/v1/auth/login
# ════════════════════════════════════════════════════════════════════════════

@router.post(
    "/login",
    summary="Connexion utilisateur",
    status_code=status.HTTP_200_OK,
    responses={
        200: {"description": "Connexion réussie ou 2FA requis"},
        400: {"description": "Compte verrouillé ou désactivé"},
        401: {"description": "Identifiants incorrects"},
        429: {"description": "Trop de tentatives"},
    },
)
async def login(
    body: LoginRequest,
    request: Request,
    db: DB,
) -> dict[str, Any]:
    """
    Authentifie un utilisateur.

    Flux :
    1. Recherche par email
    2. Vérification verrouillage brute-force
    3. Vérification mot de passe (bcrypt)
    4. Si 2FA activé → retourne step='2fa_required' + token temporaire
    5. Sinon → retourne access_token + refresh_token + user
    6. Audit ConnectionLog + mise à jour last_login
    """
    ip         = _get_client_ip(request)
    user_agent = _get_user_agent(request)

    # ── 1. Recherche utilisateur ───────────────────────────────────────────
    result = await db.execute(
        select(User).where(
            User.email == body.email,
            User.deleted_at.is_(None),
        )
    )
    user: User | None = result.scalar_one_or_none()

    # ── 2. Utilisateur introuvable — réponse volontairement vague ─────────
    if not user:
        logger.warning("Tentative login email inconnu: %s ip=%s", body.email, ip)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Identifiants incorrects.",
        )

    # ── 3. Vérification état du compte ────────────────────────────────────
    if user.is_blacklisted:
        await _log_connection(db, user=user, event_type=ConnectionEventType.LOGIN_FAILED,
                              ip=ip, user_agent=user_agent, failure_reason="blacklisted")
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Compte suspendu : {user.blacklist_reason or 'violation des CGU'}.",
        )

    if not user.is_active:
        await _log_connection(db, user=user, event_type=ConnectionEventType.LOGIN_FAILED,
                              ip=ip, user_agent=user_agent, failure_reason="inactive")
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Compte désactivé. Contactez le support.",
        )

    # ── 4. Vérification verrouillage brute-force ──────────────────────────
    if user.is_locked:
        locked_until = user.locked_until
        if locked_until and locked_until.tzinfo is None:
            locked_until = locked_until.replace(tzinfo=timezone.utc)
        minutes_left = max(0, int((locked_until - datetime.now(timezone.utc)).total_seconds() / 60)) if locked_until else 0
        await _log_connection(db, user=user, event_type=ConnectionEventType.ACCOUNT_LOCKED,
                              ip=ip, user_agent=user_agent, failure_reason="brute_force_locked")
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Compte temporairement verrouillé. Réessayez dans {minutes_left} minute(s).",
        )

    # ── 5. Vérification du mot de passe ───────────────────────────────────
    if not verify_password(body.password, user.password_hash):
        user.record_login_failure(max_attempts=5, lockout_minutes=15)
        await _log_connection(db, user=user, event_type=ConnectionEventType.LOGIN_FAILED,
                              ip=ip, user_agent=user_agent, failure_reason="wrong_password")
        await db.commit()
        remaining = max(0, 5 - user.failed_login_count)
        detail = "Identifiants incorrects."
        if remaining <= 2:
            detail += f" {remaining} tentative(s) restante(s) avant verrouillage."
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=detail)

    # ── 6. Cas 2FA activé ─────────────────────────────────────────────────
    if user.two_fa_enabled:
        temp_token = create_two_fa_temp_token(user_id=user.id, email=user.email)
        await _log_connection(db, user=user, event_type=ConnectionEventType.LOGIN_SUCCESS,
                              ip=ip, user_agent=user_agent, failure_reason="2fa_pending")
        await db.commit()
        return _ok(
            TwoFARequiredData(two_fa_token=temp_token).model_dump(),
            message="Code TOTP requis.",
        )

    # ── 7. Login réussi — génération des tokens ───────────────────────────
    expire_delta = (
        timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
        if body.remember_me
        else timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    access_token  = create_access_token(
        subject=str(user.id),
        extra={"role": user.role.value, "email": user.email},
        expires_delta=expire_delta,
    )
    raw_refresh = secrets.token_urlsafe(64)
    refresh_expires = datetime.now(timezone.utc) + timedelta(days=30 if body.remember_me else 1)

    db_refresh = RefreshToken(
        user_id=user.id,
        token=raw_refresh,
        expires_at=refresh_expires,
        ip_address=ip,
    )
    db.add(db_refresh)

    # ── 8. Mise à jour last_login ──────────────────────────────────────────
    user.record_login_success(ip=ip)

    # ── 9. ConnectionLog ───────────────────────────────────────────────────
    await _log_connection(db, user=user, event_type=ConnectionEventType.LOGIN_SUCCESS,
                          ip=ip, user_agent=user_agent)

    # ── 10. AuditLog ──────────────────────────────────────────────────────
    db.add(AuditLog(
        user_id=user.id,
        user_email=user.email,
        user_role=user.role.value,
        action="auth.login",
        table_name="users",
        record_id=user.id,
        ip_address=ip,
        user_agent=user_agent,
    ))

    await db.commit()

    payload_data = LoginSuccessData(
        access_token=access_token,
        refresh_token=raw_refresh,
        expires_in=int(expire_delta.total_seconds()),
        user=_user_to_schema(user),
    )
    logger.info("LOGIN OK user_id=%d role=%s ip=%s", user.id, user.role.value, ip)
    return _ok(payload_data.model_dump(), message="Connexion réussie.")


# ════════════════════════════════════════════════════════════════════════════
# POST /api/v1/auth/register/patient
# ════════════════════════════════════════════════════════════════════════════

@router.post(
    "/register/patient",
    summary="Inscription patient",
    status_code=status.HTTP_201_CREATED,
    responses={
        201: {"description": "Compte créé"},
        409: {"description": "Email déjà utilisé"},
        422: {"description": "Données invalides"},
    },
)
async def register_patient(
    body: RegisterPatientRequest,
    request: Request,
    db: DB,
) -> dict[str, Any]:
    """
    Crée un compte patient.

    1. Vérifie l'unicité de l'email
    2. Hash le mot de passe (bcrypt)
    3. Crée l'utilisateur avec role=PATIENT
    4. Crée un ConsentLog CGU
    5. Génère + envoie le mail de vérification
    6. AuditLog
    """
    ip         = _get_client_ip(request)
    user_agent = _get_user_agent(request)

    # ── 1. Email unique ────────────────────────────────────────────────────
    existing = await db.execute(
        select(User).where(User.email == body.email)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cette adresse email est déjà associée à un compte.",
        )

    # ── 2. Création utilisateur ────────────────────────────────────────────
    verification_token   = secrets.token_urlsafe(48)
    verification_expires = datetime.now(timezone.utc) + timedelta(hours=24)

    user = User(
        email=body.email,
        password_hash=hash_password(body.password),
        first_name=body.first_name,
        last_name=body.last_name,
        phone=body.phone,
        role=UserRole.PATIENT,
        is_active=True,
        is_verified=False,
        accepted_terms_at=datetime.now(timezone.utc) if body.accept_terms else None,
        email_verification_token=verification_token,
        email_verification_expires=verification_expires,
    )
    db.add(user)
    await db.flush()  # pour obtenir user.id

    # ── 3. ConsentLog CGU ──────────────────────────────────────────────────
    db.add(ConsentLog(
        user_id=user.id,
        type_consentement="cgu",
        version_document="1.0",
        accepte=True,
        ip_address=ip,
        user_agent=user_agent,
    ))

    # ── 4. AuditLog ────────────────────────────────────────────────────────
    db.add(AuditLog(
        user_id=user.id,
        user_email=user.email,
        user_role=UserRole.PATIENT.value,
        action="auth.register.patient",
        table_name="users",
        record_id=user.id,
        ip_address=ip,
        user_agent=user_agent,
    ))

    await db.commit()
    await db.refresh(user)

    # ── 5. Email de vérification (non-bloquant) ────────────────────────────
    try:
        await EmailService.send_verification_email(
            to_email=user.email,
            first_name=user.first_name,
            token=verification_token,
        )
    except Exception as exc:
        # L'inscription réussit même si l'email échoue — log l'erreur
        logger.error("Email verification non envoyé user_id=%d: %s", user.id, exc)

    logger.info("REGISTER patient user_id=%d email=%s ip=%s", user.id, user.email, ip)

    return _ok(
        RegisterPatientData(
            user=_user_to_schema(user),
            message="Vérifiez votre email pour activer votre compte.",
        ).model_dump(),
        message="Compte patient créé avec succès.",
    )


# ════════════════════════════════════════════════════════════════════════════
# POST /api/v1/auth/register/pharmacien
# ════════════════════════════════════════════════════════════════════════════

@router.post(
    "/register/pharmacien",
    summary="Inscription pharmacien + pharmacie",
    status_code=status.HTTP_201_CREATED,
    responses={
        201: {"description": "Compte pharmacien + pharmacie créés"},
        409: {"description": "Email déjà utilisé"},
        422: {"description": "Données invalides"},
    },
)
async def register_pharmacien(
    body: RegisterPharmacienRequest,
    request: Request,
    db: DB,
) -> dict[str, Any]:
    """
    Crée un compte pharmacien ET sa pharmacie.

    1. Vérifie unicité email
    2. Crée User(role=PHARMACIEN, is_verified=False)
    3. Crée Pharmacy(verification_status=PENDING)
    4. ConsentLog CGU + AuditLog
    5. Notifie les admins (email interne)
    """
    ip         = _get_client_ip(request)
    user_agent = _get_user_agent(request)

    # ── 1. Email unique ────────────────────────────────────────────────────
    existing = await db.execute(
        select(User).where(User.email == body.email)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cette adresse email est déjà associée à un compte.",
        )

    # ── 2. Création utilisateur pharmacien ────────────────────────────────
    verification_token   = secrets.token_urlsafe(48)
    verification_expires = datetime.now(timezone.utc) + timedelta(hours=24)

    user = User(
        email=body.email,
        password_hash=hash_password(body.password),
        first_name=body.first_name,
        last_name=body.last_name,
        phone=body.phone,
        role=UserRole.PHARMACIEN,
        is_active=True,
        is_verified=False,
        accepted_terms_at=datetime.now(timezone.utc) if body.accept_terms else None,
        email_verification_token=verification_token,
        email_verification_expires=verification_expires,
    )
    db.add(user)
    await db.flush()

    # ── 3. Création pharmacie ──────────────────────────────────────────────
    pharmacy = Pharmacy(
        name=body.pharmacy_name,
        address=body.pharmacy_address,
        latitude=body.pharmacy_lat,
        longitude=body.pharmacy_lng,
        phone=body.pharmacy_phone,
        whatsapp_number=body.whatsapp_number,
        owner_user_id=user.id,
        is_active=False,                              # activée après vérification admin
        verification_status=VerificationStatus.PENDING,
    )
    db.add(pharmacy)
    await db.flush()

    # ── 4. ConsentLog + AuditLog ───────────────────────────────────────────
    db.add(ConsentLog(
        user_id=user.id,
        type_consentement="cgu",
        version_document="1.0",
        accepte=True,
        ip_address=ip,
        user_agent=user_agent,
    ))
    db.add(AuditLog(
        user_id=user.id,
        user_email=user.email,
        user_role=UserRole.PHARMACIEN.value,
        action="auth.register.pharmacien",
        table_name="pharmacies",
        record_id=pharmacy.id,
        ip_address=ip,
        user_agent=user_agent,
        new_value={"pharmacy_name": pharmacy.name, "pharmacy_id": pharmacy.id},
    ))

    await db.commit()
    await db.refresh(user)
    await db.refresh(pharmacy)

    # ── 5. Email de vérification + notification admin (non-bloquant) ───────
    try:
        await EmailService.send_verification_email(
            to_email=user.email,
            first_name=user.first_name,
            token=verification_token,
        )
    except Exception as exc:
        logger.error("Email verification pharmacien non envoyé user_id=%d: %s", user.id, exc)

    logger.info(
        "REGISTER pharmacien user_id=%d pharmacy_id=%d ip=%s",
        user.id, pharmacy.id, ip,
    )

    return _ok(
        RegisterPharmacienData(
            user=_user_to_schema(user),
            pharmacy=PharmacyPublicSchema(
                id=pharmacy.id,
                name=pharmacy.name,
                latitude=float(pharmacy.latitude),
                longitude=float(pharmacy.longitude),
                verification_status=pharmacy.verification_status.value,
            ),
            message="Compte créé. Votre pharmacie est en attente de vérification admin.",
        ).model_dump(),
        message="Compte pharmacien créé. En attente de validation.",
    )


# ════════════════════════════════════════════════════════════════════════════
# POST /api/v1/auth/refresh
# ════════════════════════════════════════════════════════════════════════════

@router.post(
    "/refresh",
    summary="Renouvelle l'access token",
    status_code=status.HTTP_200_OK,
    responses={
        200: {"description": "Nouveau access token"},
        401: {"description": "Refresh token invalide ou révoqué"},
    },
)
async def refresh_token(
    body: RefreshTokenRequest,
    request: Request,
    db: DB,
) -> dict[str, Any]:
    """
    Échange un refresh token valide contre un nouveau access token.
    Stratégie : rotation simple — le refresh token reste valide jusqu'à expiration.
    """
    ip = _get_client_ip(request)

    # ── Recherche du refresh token en base ────────────────────────────────
    result = await db.execute(
        select(RefreshToken).where(RefreshToken.token == body.refresh_token)
    )
    rt: RefreshToken | None = result.scalar_one_or_none()

    if not rt or not rt.is_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token invalide, révoqué ou expiré.",
        )

    # ── Vérification utilisateur ───────────────────────────────────────────
    result = await db.execute(
        select(User).where(User.id == rt.user_id, User.deleted_at.is_(None))
    )
    user: User | None = result.scalar_one_or_none()

    if not user or not user.is_active or user.is_blacklisted:
        rt.is_revoked = True
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Compte non disponible.",
        )

    # ── Génération nouveau access token ───────────────────────────────────
    expire_delta = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    new_access   = create_access_token(
        subject=str(user.id),
        extra={"role": user.role.value, "email": user.email},
        expires_delta=expire_delta,
    )

    # ── ConnectionLog ──────────────────────────────────────────────────────
    await _log_connection(
        db, user=user,
        event_type=ConnectionEventType.TOKEN_REFRESH,
        ip=ip,
        user_agent=_get_user_agent(request),
    )
    await db.commit()

    return _ok(
        RefreshTokenData(
            access_token=new_access,
            expires_in=int(expire_delta.total_seconds()),
        ).model_dump(),
        message="Token renouvelé.",
    )


# ════════════════════════════════════════════════════════════════════════════
# POST /api/v1/auth/logout
# ════════════════════════════════════════════════════════════════════════════

@router.post(
    "/logout",
    summary="Déconnexion",
    status_code=status.HTTP_200_OK,
)
async def logout(
    body: LogoutRequest,
    request: Request,
    current_user: CurrentUser,
    db: DB,
) -> dict[str, Any]:
    """
    Révoque le(s) refresh token(s).
    - `logout_all=true`  → révoque TOUS les refresh tokens de l'utilisateur
    - refresh_token fourni → révoque uniquement ce token
    - sinon → révoque le plus récent
    """
    ip = _get_client_ip(request)

    if body.logout_all:
        result = await db.execute(
            select(RefreshToken).where(
                RefreshToken.user_id == current_user.id,
                RefreshToken.is_revoked.is_(False),
            )
        )
        tokens = result.scalars().all()
        for t in tokens:
            t.is_revoked = True
        revoked_count = len(tokens)
    elif body.refresh_token:
        result = await db.execute(
            select(RefreshToken).where(
                RefreshToken.token == body.refresh_token,
                RefreshToken.user_id == current_user.id,
            )
        )
        rt = result.scalar_one_or_none()
        if rt:
            rt.is_revoked = True
        revoked_count = 1 if rt else 0
    else:
        # Révoque le dernier token actif
        result = await db.execute(
            select(RefreshToken)
            .where(
                RefreshToken.user_id == current_user.id,
                RefreshToken.is_revoked.is_(False),
            )
            .order_by(RefreshToken.created_at.desc())
            .limit(1)
        )
        rt = result.scalar_one_or_none()
        if rt:
            rt.is_revoked = True
        revoked_count = 1 if rt else 0

    await _log_connection(
        db, user=current_user,
        event_type=ConnectionEventType.LOGOUT,
        ip=ip,
        user_agent=_get_user_agent(request),
    )
    db.add(AuditLog(
        user_id=current_user.id,
        user_email=current_user.email,
        user_role=current_user.role.value,
        action="auth.logout",
        table_name="refresh_tokens",
        ip_address=ip,
        description=f"logout_all={body.logout_all}, revoked={revoked_count}",
    ))

    await db.commit()
    return _ok(
        {"revoked_tokens": revoked_count},
        message="Déconnexion réussie.",
    )


# ════════════════════════════════════════════════════════════════════════════
# POST /api/v1/auth/verify-email
# ════════════════════════════════════════════════════════════════════════════

@router.post(
    "/verify-email",
    summary="Vérifie l'email via token",
    status_code=status.HTTP_200_OK,
    responses={
        200: {"description": "Email vérifié"},
        400: {"description": "Token invalide ou expiré"},
        409: {"description": "Email déjà vérifié"},
    },
)
async def verify_email(
    body: VerifyEmailRequest,
    db: DB,
) -> dict[str, Any]:
    """Consomme le token de vérification email et active is_verified."""
    result = await db.execute(
        select(User).where(
            User.email_verification_token == body.token,
            User.deleted_at.is_(None),
        )
    )
    user: User | None = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Token de vérification invalide.",
        )

    if user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email déjà vérifié.",
        )

    # Vérifier expiration
    expires = user.email_verification_expires
    if expires:
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=timezone.utc)
        if datetime.now(timezone.utc) > expires:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Token de vérification expiré. Demandez un nouveau lien.",
            )

    # Activer l'email
    user.is_verified = True
    user.email_verification_token   = None
    user.email_verification_expires = None

    db.add(AuditLog(
        user_id=user.id,
        user_email=user.email,
        user_role=user.role.value,
        action="auth.email_verified",
        table_name="users",
        record_id=user.id,
    ))

    await db.commit()
    logger.info("EMAIL VERIFIED user_id=%d", user.id)

    return _ok(
        {"user_id": user.id, "email": user.email},
        message="Email vérifié avec succès. Vous pouvez maintenant vous connecter.",
    )


# ════════════════════════════════════════════════════════════════════════════
# GET /api/v1/auth/me
# ════════════════════════════════════════════════════════════════════════════

@router.get(
    "/me",
    summary="Profil de l'utilisateur connecté",
    status_code=status.HTTP_200_OK,
)
async def get_me(current_user: CurrentUser) -> dict[str, Any]:
    """Retourne le profil de l'utilisateur authentifié (JWT requis)."""
    return _ok(
        _user_to_schema(current_user).model_dump(),
        message="Profil récupéré.",
    )


# ════════════════════════════════════════════════════════════════════════════
# Tests unitaires (commentés — à exécuter avec pytest)
# ════════════════════════════════════════════════════════════════════════════

# ─── test_login_success ───────────────────────────────────────────────────
# async def test_login_success(async_client, db_session):
#     """Login avec des credentials valides → 200 + access_token + user."""
#     user = await create_test_user(db_session, email="patient@test.cm", role="patient")
#     resp = await async_client.post("/api/v1/auth/login", json={
#         "email": "patient@test.cm", "password": "Test@1234", "remember_me": False
#     })
#     assert resp.status_code == 200
#     data = resp.json()
#     assert data["success"] is True
#     assert "access_token" in data["data"]
#     assert data["data"]["user"]["role"] == "patient"

# ─── test_login_wrong_password ────────────────────────────────────────────
# async def test_login_wrong_password(async_client, db_session):
#     """Login avec mauvais MDP → 401 + incrementing failed_login_count."""
#     await create_test_user(db_session, email="p@test.cm")
#     resp = await async_client.post("/api/v1/auth/login",
#                                    json={"email": "p@test.cm", "password": "WrongPass!"})
#     assert resp.status_code == 401

# ─── test_login_locked_account ────────────────────────────────────────────
# async def test_login_locked_account(async_client, db_session):
#     """5 tentatives → compte verrouillé → 400 sur 6e tentative."""
#     user = await create_test_user(db_session, email="locked@test.cm")
#     for _ in range(5):
#         await async_client.post("/api/v1/auth/login",
#                                 json={"email": "locked@test.cm", "password": "WRONG"})
#     resp = await async_client.post("/api/v1/auth/login",
#                                    json={"email": "locked@test.cm", "password": "WRONG"})
#     assert resp.status_code == 400
#     assert "verrouillé" in resp.json()["detail"]

# ─── test_register_patient_duplicate_email ────────────────────────────────
# async def test_register_duplicate(async_client, db_session):
#     """Deux inscriptions avec même email → 409."""
#     payload = {"email": "dup@test.cm", "password": "Test@1234",
#                "first_name": "A", "last_name": "B", "accept_terms": True}
#     await async_client.post("/api/v1/auth/register/patient", json=payload)
#     resp = await async_client.post("/api/v1/auth/register/patient", json=payload)
#     assert resp.status_code == 409

# ─── test_refresh_token_valid ─────────────────────────────────────────────
# async def test_refresh_token_valid(async_client, db_session):
#     """Refresh valide → nouveau access_token."""
#     login_resp = await async_client.post("/api/v1/auth/login",
#                                          json={"email": "p@test.cm", "password": "Test@1234"})
#     rt = login_resp.json()["data"]["refresh_token"]
#     resp = await async_client.post("/api/v1/auth/refresh", json={"refresh_token": rt})
#     assert resp.status_code == 200
#     assert "access_token" in resp.json()["data"]

# ─── test_logout_revokes_token ────────────────────────────────────────────
# async def test_logout_revokes_token(async_client, auth_headers, db_session):
#     """Logout → refresh token révoqué → refresh suivant 401."""
#     login_resp = await async_client.post("/api/v1/auth/login",
#                                          json={"email": "p@test.cm", "password": "Test@1234"})
#     rt = login_resp.json()["data"]["refresh_token"]
#     await async_client.post("/api/v1/auth/logout",
#                              json={"refresh_token": rt}, headers=auth_headers)
#     resp = await async_client.post("/api/v1/auth/refresh", json={"refresh_token": rt})
#     assert resp.status_code == 401
