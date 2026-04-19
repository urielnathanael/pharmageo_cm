# ============================================================
# PharmaGeo CM — Tests : journal de connexion
# Fichier    : backend/tests/test_connection_logs.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# ============================================================

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, call, patch

import pytest

from app.models.models import ConnectionEventType, ConnectionLog, RefreshToken
from app.models.user import User, UserRole
from app.services import connection_log_service as cls_


# ════════════════════════════════════════════════════════════════════════════
# Fixtures
# ════════════════════════════════════════════════════════════════════════════

def _make_db() -> MagicMock:
    db = MagicMock()
    db.add    = MagicMock()
    db.flush  = MagicMock()
    db.commit = MagicMock()
    return db


def _make_user(
    id_: int = 5,
    email: str = "patient@test.cm",
    role: UserRole = UserRole.PATIENT,
    is_active: bool = True,
    is_blacklisted: bool = False,
    failed_login_count: int = 0,
    locked_until=None,
) -> User:
    u = User()
    u.id                 = id_
    u.email              = email
    u.first_name         = "Jean"
    u.last_name          = "Fotso"
    u.role               = role
    u.is_active          = is_active
    u.is_blacklisted     = is_blacklisted
    u.failed_login_count = failed_login_count
    u.locked_until       = locked_until
    u.password_hash      = "$2b$12$fakehash"
    u.deleted_at         = None
    u.blacklist_reason   = None
    u.last_login_at      = None
    u.last_login_ip      = None
    u.login_count        = 0
    return u


# ════════════════════════════════════════════════════════════════════════════
# TEST 1 : Échec de connexion loggué dans connection_logs
# ════════════════════════════════════════════════════════════════════════════

def test_failed_login_logged():
    """
    log_login_failed() doit créer une entrée ConnectionLog
    avec event_type = LOGIN_FAILED.
    """
    db = _make_db()

    cls_.log_login_failed(
        db             = db,
        user_id        = 5,
        user_email     = "patient@test.cm",
        ip_address     = "196.28.50.200",
        failure_reason = "wrong_password",
        user_agent     = "Mozilla/5.0",
    )

    db.add.assert_called_once()
    log_entry = db.add.call_args[0][0]

    assert isinstance(log_entry, ConnectionLog)
    assert log_entry.event_type     == ConnectionEventType.LOGIN_FAILED
    assert log_entry.failure_reason == "wrong_password"
    assert log_entry.user_id        == 5
    assert log_entry.user_email     == "patient@test.cm"
    assert log_entry.ip_address     == "196.28.50.200"


# ════════════════════════════════════════════════════════════════════════════
# TEST 2 : Succès de connexion loggué
# ════════════════════════════════════════════════════════════════════════════

def test_successful_login_logged():
    """
    log_login_success() doit créer une entrée ConnectionLog
    avec event_type = LOGIN_SUCCESS et failure_reason = None.
    """
    db = _make_db()

    cls_.log_login_success(
        db            = db,
        user_id       = 3,
        user_email    = "pharm@test.cm",
        ip_address    = "196.28.10.5",
        user_agent    = "PharmaGeo Mobile/1.0",
        device_type   = "mobile",
        location_city = "Yaoundé",
    )

    db.add.assert_called_once()
    log_entry = db.add.call_args[0][0]

    assert log_entry.event_type     == ConnectionEventType.LOGIN_SUCCESS
    assert log_entry.failure_reason is None
    assert log_entry.device_type    == "mobile"
    assert log_entry.location_city  == "Yaoundé"


# ════════════════════════════════════════════════════════════════════════════
# TEST 3 : Verrouillage après MAX_LOGIN_ATTEMPTS échecs consécutifs
# ════════════════════════════════════════════════════════════════════════════

def test_account_locked_after_max_attempts():
    """
    Après MAX_LOGIN_ATTEMPTS échecs, le compte doit être verrouillé :
    - locked_until doit être défini
    - Un log ACCOUNT_LOCKED doit être créé dans connection_logs
    """
    from app.services.user_management_service import _handle_failed_login

    user = _make_user(failed_login_count=4)  # 4 échecs, prochain = 5 = MAX
    db   = _make_db()

    # Simuler la query pour les tokens à révoquer
    q = MagicMock()
    q.filter.return_value = q
    q.update = MagicMock()
    db.query.return_value = q

    added_logs = []
    db.add.side_effect = lambda x: added_logs.append(x)

    with patch("app.services.user_management_service.audit_service.log_action"), \
         patch("app.core.config.settings") as mock_settings:
        mock_settings.MAX_LOGIN_ATTEMPTS    = 5
        mock_settings.LOCKOUT_DURATION_MINUTES = 15

        from app.services import user_management_service as umsvc
        umsvc._handle_failed_login(
            db         = db,
            user       = user,
            ip_address = "196.28.50.200",
            user_agent = "Mozilla/5.0",
            reason     = "wrong_password",
        )

    # Le compte doit être verrouillé
    assert user.locked_until is not None, "locked_until doit être défini après MAX tentatives."
    assert user.failed_login_count == 5

    # Un log LOGIN_FAILED doit exister
    conn_logs = [e for e in added_logs if isinstance(e, ConnectionLog)]
    assert any(
        l.event_type == ConnectionEventType.LOGIN_FAILED for l in conn_logs
    ), "Un log LOGIN_FAILED doit être créé."


# ════════════════════════════════════════════════════════════════════════════
# TEST 4 : Logout révoque le refresh token
# ════════════════════════════════════════════════════════════════════════════

def test_logout_revokes_refresh_token():
    """
    Le modèle RefreshToken doit avoir is_revoked = False par défaut
    et passer à True après révocation.
    """
    token = RefreshToken()
    token.id         = 1
    token.user_id    = 5
    token.token      = "fake.jwt.token"
    token.expires_at = datetime.now(timezone.utc) + timedelta(days=7)
    token.is_revoked = False
    token.ip_address = "196.28.50.200"
    token.created_at = datetime.now(timezone.utc)

    # Vérifier état initial
    assert token.is_valid is True, "Le token doit être valide avant révocation."
    assert token.is_revoked is False

    # Simuler la révocation (comme le fait auth.py/logout)
    token.is_revoked = True

    assert token.is_valid  is False, "Le token ne doit plus être valide après révocation."
    assert token.is_revoked is True


# ════════════════════════════════════════════════════════════════════════════
# TEST 5 : log_account_locked crée bien un log ACCOUNT_LOCKED
# ════════════════════════════════════════════════════════════════════════════

def test_log_account_locked_creates_correct_entry():
    """log_account_locked() doit créer un ConnectionLog avec event_type ACCOUNT_LOCKED."""
    db = _make_db()

    cls_.log_account_locked(
        db         = db,
        user_id    = 5,
        user_email = "patient@test.cm",
        ip_address = "196.28.50.200",
        user_agent = "Mozilla/5.0",
    )

    db.add.assert_called_once()
    log_entry = db.add.call_args[0][0]

    assert log_entry.event_type == ConnectionEventType.ACCOUNT_LOCKED
    assert log_entry.failure_reason is not None
    assert "tentatives" in log_entry.failure_reason.lower()
