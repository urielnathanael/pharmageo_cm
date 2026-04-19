# ============================================================
# PharmaGeo CM — Service journal de connexion
# Fichier    : backend/app/services/connection_log_service.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Description: Enregistre chaque événement d'authentification
#              dans connection_logs.
# ============================================================

from __future__ import annotations

from datetime import datetime, timezone

from loguru import logger
from sqlalchemy.orm import Session

from app.models.models import ConnectionLog, ConnectionEventType


def log_connection(
    db:             Session,
    user_id:        int | None,
    user_email:     str | None,
    event_type:     ConnectionEventType,
    ip_address:     str,
    user_agent:     str | None      = None,
    failure_reason: str | None      = None,
    device_type:    str | None      = None,
    location_city:  str | None      = None,
) -> ConnectionLog:
    """
    Enregistre un événement d'authentification dans connection_logs.

    Appelé à chaque :
      - login_success / login_failed
      - logout
      - token_refresh
      - password_reset_request / password_reset_success
      - account_locked / account_unlocked

    Args:
        db:             Session SQLAlchemy active.
        user_id:        ID utilisateur (None si inconnu, ex. email inexistant).
        user_email:     Email dénormalisé pour traçabilité post-suppression.
        event_type:     Type d'événement (ConnectionEventType).
        ip_address:     IP du client.
        user_agent:     User-Agent HTTP.
        failure_reason: Motif d'échec (ex. 'wrong_password', 'email_not_found').
        device_type:    'mobile', 'desktop', 'tablet'.
        location_city:  Ville détectée si dispo (ex. 'Yaoundé', 'Douala').

    Returns:
        L'instance ConnectionLog créée.
    """
    entry = ConnectionLog(
        user_id        = user_id,
        user_email     = user_email,
        event_type     = event_type,
        ip_address     = ip_address,
        user_agent     = user_agent,
        device_type    = device_type,
        location_city  = location_city,
        failure_reason = failure_reason,
        created_at     = datetime.now(timezone.utc),
    )

    db.add(entry)
    db.flush()

    # ── Log Loguru ────────────────────────────────────────────────────────────
    level = _event_to_log_level(event_type)
    msg = (
        f"[CONN] event={event_type.value} | "
        f"user={user_email or 'inconnu'} | "
        f"ip={ip_address} | "
        f"device={device_type or '-'} | "
        f"city={location_city or '-'}"
    )
    if failure_reason:
        msg += f" | reason={failure_reason}"
    logger.log(level, msg)

    return entry


def _event_to_log_level(event_type: ConnectionEventType) -> str:
    if event_type in (
        ConnectionEventType.ACCOUNT_LOCKED,
        ConnectionEventType.LOGIN_FAILED,
    ):
        return "WARNING"
    return "INFO"


# ── Helpers raccourcis ────────────────────────────────────────────────────────

def log_login_success(db: Session, user_id: int, user_email: str,
                      ip_address: str, user_agent: str | None = None,
                      device_type: str | None = None,
                      location_city: str | None = None) -> ConnectionLog:
    return log_connection(db, user_id, user_email,
                          ConnectionEventType.LOGIN_SUCCESS,
                          ip_address, user_agent,
                          device_type=device_type,
                          location_city=location_city)


def log_login_failed(db: Session, user_id: int | None, user_email: str | None,
                     ip_address: str, failure_reason: str,
                     user_agent: str | None = None,
                     device_type: str | None = None) -> ConnectionLog:
    return log_connection(db, user_id, user_email,
                          ConnectionEventType.LOGIN_FAILED,
                          ip_address, user_agent,
                          failure_reason=failure_reason,
                          device_type=device_type)


def log_logout(db: Session, user_id: int, user_email: str,
               ip_address: str, user_agent: str | None = None) -> ConnectionLog:
    return log_connection(db, user_id, user_email,
                          ConnectionEventType.LOGOUT,
                          ip_address, user_agent)


def log_account_locked(db: Session, user_id: int, user_email: str,
                       ip_address: str, user_agent: str | None = None) -> ConnectionLog:
    return log_connection(db, user_id, user_email,
                          ConnectionEventType.ACCOUNT_LOCKED,
                          ip_address, user_agent,
                          failure_reason="Trop de tentatives de connexion échouées")


def log_account_unlocked(db: Session, user_id: int, user_email: str,
                         ip_address: str) -> ConnectionLog:
    return log_connection(db, user_id, user_email,
                          ConnectionEventType.ACCOUNT_UNLOCKED,
                          ip_address)


def log_token_refresh(db: Session, user_id: int, user_email: str,
                      ip_address: str, user_agent: str | None = None) -> ConnectionLog:
    return log_connection(db, user_id, user_email,
                          ConnectionEventType.TOKEN_REFRESH,
                          ip_address, user_agent)


def log_password_reset_request(db: Session, user_id: int, user_email: str,
                                ip_address: str) -> ConnectionLog:
    return log_connection(db, user_id, user_email,
                          ConnectionEventType.PASSWORD_RESET_REQUEST,
                          ip_address)


def log_password_reset_success(db: Session, user_id: int, user_email: str,
                                ip_address: str) -> ConnectionLog:
    return log_connection(db, user_id, user_email,
                          ConnectionEventType.PASSWORD_RESET_SUCCESS,
                          ip_address)
