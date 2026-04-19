# ============================================================
# PharmaGeo CM — Service d'audit centralisé
# Fichier    : backend/app/services/audit_service.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Description: Toute action sensible DOIT passer par ce service.
#              Écrit en base (audit_logs) ET dans Loguru.
# ============================================================

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from loguru import logger
from sqlalchemy.orm import Session

from app.models.models import AuditLog
from app.models.models import User


def log_action(
    db:          Session,
    user:        User | None,
    action:      str,
    table_name:  str | None     = None,
    record_id:   int | None     = None,
    old_value:   dict | None    = None,
    new_value:   dict | None    = None,
    description: str | None     = None,
    ip_address:  str | None     = None,
    user_agent:  str | None     = None,
    session_id:  str | None     = None,
) -> AuditLog:
    """
    Enregistre une action dans audit_logs ET dans Loguru.
    """
    user_id    = user.id    if user else None
    user_email = user.email if user else None
    user_role  = user.role.value if user else None

    audit_entry = AuditLog(
        user_id     = user_id,
        user_email  = user_email,
        user_role   = user_role,
        action      = action,
        table_name  = table_name,
        record_id   = record_id,
        old_value   = old_value,
        new_value   = new_value,
        description = description,
        ip_address  = ip_address,
        user_agent  = user_agent,
        session_id  = session_id,
        created_at  = datetime.now(timezone.utc),
    )

    db.add(audit_entry)
    db.flush()

    _log_to_loguru(
        action      = action,
        user_email  = user_email,
        user_role   = user_role,
        table_name  = table_name,
        record_id   = record_id,
        description = description,
        ip_address  = ip_address,
    )

    return audit_entry


def _log_to_loguru(
    action:      str,
    user_email:  str | None,
    user_role:   str | None,
    table_name:  str | None,
    record_id:   int | None,
    description: str | None,
    ip_address:  str | None,
) -> None:
    level = _action_to_log_level(action)
    msg = (
        f"[AUDIT] action={action} | "
        f"user={user_email or 'système'} ({user_role or '-'}) | "
        f"table={table_name or '-'} | "
        f"record_id={record_id or '-'} | "
        f"ip={ip_address or '-'} | "
        f"desc={description or ''}"
    )
    logger.log(level, msg)


def _action_to_log_level(action: str) -> str:
    critical_actions = {
        "BLACKLIST", "DELETE", "ACCOUNT_LOCKED",
        "PASSWORD_RESET_FORCED", "REJECT_PHARMACY",
    }
    warning_actions = {
        "DEACTIVATE", "UNBLACKLIST", "ACCOUNT_UNLOCKED",
        "LOGOUT", "LOGIN",
    }
    if action in critical_actions:
        return "WARNING"
    if action in warning_actions:
        return "INFO"
    return "INFO"


# ── Helpers raccourcis ────────────────────────────────────────────────────────

def log_create(db: Session, user: User | None, table: str, record_id: int,
               new_value: dict, description: str | None = None,
               ip_address: str | None = None, user_agent: str | None = None) -> AuditLog:
    return log_action(db, user, "CREATE", table, record_id,
                      None, new_value, description, ip_address, user_agent)


def log_update(db: Session, user: User | None, table: str, record_id: int,
               old_value: dict, new_value: dict, description: str | None = None,
               ip_address: str | None = None, user_agent: str | None = None) -> AuditLog:
    return log_action(db, user, "UPDATE", table, record_id,
                      old_value, new_value, description, ip_address, user_agent)


def log_login(db: Session, user: User, ip_address: str | None = None,
              user_agent: str | None = None) -> AuditLog:
    return log_action(db, user, "LOGIN", "users", user.id,
                      None, None, f"Connexion réussie de {user.email}",
                      ip_address, user_agent)


def log_logout(db: Session, user: User, ip_address: str | None = None,
               user_agent: str | None = None) -> AuditLog:
    return log_action(db, user, "LOGOUT", "users", user.id,
                      None, None, f"Déconnexion de {user.email}",
                      ip_address, user_agent)


class AuditService:
    @staticmethod
    def log_action(*args, **kwargs):
        return log_action(*args, **kwargs)

    @staticmethod
    def log_create(*args, **kwargs):
        return log_create(*args, **kwargs)

    @staticmethod
    def log_update(*args, **kwargs):
        return log_update(*args, **kwargs)

    @staticmethod
    def log_login(*args, **kwargs):
        return log_login(*args, **kwargs)

    @staticmethod
    def log_logout(*args, **kwargs):
        return log_logout(*args, **kwargs)
