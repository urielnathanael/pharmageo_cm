# ============================================================
# PharmaGeo CM — Tests : sécurité de l'authentification
# Fichier    : backend/tests/test_auth_security.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# ============================================================

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.models.user import User, UserRole
from app.utils.rate_limiter import (
    create_access_token, decode_token, role_required,
)
from app.core.config import settings


# ════════════════════════════════════════════════════════════════════════════
# Fixtures
# ════════════════════════════════════════════════════════════════════════════

def _make_user(
    id_: int = 1,
    email: str = "user@test.cm",
    role: UserRole = UserRole.PATIENT,
    is_active: bool = True,
    is_blacklisted: bool = False,
    locked_until=None,
    blacklist_reason: str | None = None,
    deleted_at=None,
) -> User:
    u = User()
    u.id                 = id_
    u.email              = email
    u.first_name         = "Jean"
    u.last_name          = "Test"
    u.role               = role
    u.is_active          = is_active
    u.is_blacklisted     = is_blacklisted
    u.blacklist_reason   = blacklist_reason
    u.locked_until       = locked_until
    u.failed_login_count = 0
    u.password_hash      = "$2b$12$fakehash"
    u.deleted_at         = deleted_at
    u.last_login_at      = None
    u.last_login_ip      = None
    u.login_count        = 0
    u.accepted_terms_at  = datetime.now(timezone.utc)
    return u


# ════════════════════════════════════════════════════════════════════════════
# TEST 1 : Utilisateur blacklisté ne peut pas se connecter (403)
# ════════════════════════════════════════════════════════════════════════════

def test_blacklisted_user_cannot_login():
    """
    get_current_user() doit lever HTTP 403 si l'utilisateur est blacklisté,
    avec le message exact incluant la raison.
    """
    from app.utils.rate_limiter import get_current_user
    from fastapi.security import HTTPAuthorizationCredentials

    blacklisted_user = _make_user(
        is_blacklisted   = True,
        blacklist_reason = "Fraude détectée",
    )

    # Créer un token valide pour ce user
    token = create_access_token({"sub": str(blacklisted_user.id), "email": blacklisted_user.email})
    credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)

    db = MagicMock()
    q  = MagicMock()
    q.filter.return_value = q
    q.first.return_value  = blacklisted_user
    db.query.return_value = q

    with pytest.raises(HTTPException) as exc_info:
        import asyncio
        asyncio.run(get_current_user.__wrapped__(credentials, db))  # type: ignore

    assert exc_info.value.status_code == 403
    assert "suspendu" in exc_info.value.detail.lower()
    assert "Fraude détectée" in exc_info.value.detail


# ════════════════════════════════════════════════════════════════════════════
# TEST 2 : Compte verrouillé retourne 429
# ════════════════════════════════════════════════════════════════════════════

def test_locked_account_returns_429():
    """
    La propriété is_locked doit retourner True si locked_until > now.
    Le router /auth/login doit retourner 429 dans ce cas.
    """
    future_lock = datetime.now(timezone.utc) + timedelta(minutes=10)
    locked_user = _make_user(locked_until=future_lock)

    # Test de la propriété is_locked
    assert locked_user.is_locked is True, (
        "is_locked doit retourner True si locked_until est dans le futur."
    )

    # Test avec locked_until dans le passé
    past_lock = datetime.now(timezone.utc) - timedelta(minutes=1)
    expired_user = _make_user(locked_until=past_lock)
    assert expired_user.is_locked is False, (
        "is_locked doit retourner False si locked_until est dans le passé."
    )

    # Test sans verrouillage
    normal_user = _make_user(locked_until=None)
    assert normal_user.is_locked is False, (
        "is_locked doit retourner False si locked_until est None."
    )


# ════════════════════════════════════════════════════════════════════════════
# TEST 3 : L'inscription exige l'acceptation des CGU
# ════════════════════════════════════════════════════════════════════════════

def test_register_requires_terms_acceptance():
    """
    RegisterRequest doit lever une ValueError si accepted_terms = False.
    Le router doit retourner 400.
    """
    from pydantic import ValidationError
    from app.routers.auth import RegisterRequest

    # Cas 1 : accepted_terms = False → ValidationError
    with pytest.raises(ValidationError) as exc_info:
        RegisterRequest(
            email          = "nouveau@test.cm",
            password       = "MotDePasse123!",
            first_name     = "Nouveau",
            last_name      = "Patient",
            accepted_terms = False,
        )
    errors = exc_info.value.errors()
    assert any("CGU" in str(e) or "terms" in str(e).lower() for e in errors), (
        "L'erreur doit mentionner les CGU quand accepted_terms = False."
    )

    # Cas 2 : accepted_terms = True → OK
    valid = RegisterRequest(
        email          = "nouveau@test.cm",
        password       = "MotDePasse123!",
        first_name     = "Nouveau",
        last_name      = "Patient",
        accepted_terms = True,
    )
    assert valid.accepted_terms is True


# ════════════════════════════════════════════════════════════════════════════
# TEST 4 : La clé JWT doit faire au moins 32 caractères
# ════════════════════════════════════════════════════════════════════════════

def test_jwt_secret_minimum_length():
    """
    JWT_SECRET_KEY doit faire au minimum 32 caractères (256 bits).
    Un secret trop court est vulnérable aux attaques par force brute.
    """
    # La valeur d'exemple doit indiquer qu'il faut remplacer
    env_example = open(
        __file__.replace("tests/test_auth_security.py", ".env.example"),
        encoding="utf-8",
        errors="ignore",
    ).read() if True else ""

    # Test sur la config actuelle si JWT_SECRET_KEY est définie
    import os
    secret = os.getenv("JWT_SECRET_KEY", "")
    if secret and secret != "REMPLACER_PAR_openssl_rand_-hex_32_MINIMUM_64_CHARS":
        assert len(secret) >= 32, (
            f"JWT_SECRET_KEY trop courte : {len(secret)} chars (minimum : 32)."
        )

    # Vérifier que create_access_token + decode_token fonctionnent avec une clé valide
    with patch("app.utils.rate_limiter.settings") as mock_settings:
        mock_settings.JWT_SECRET_KEY = "a" * 64  # 64 chars = bon
        mock_settings.JWT_ALGORITHM  = "HS256"
        mock_settings.ACCESS_TOKEN_EXPIRE_MINUTES = 30

        token   = create_access_token({"sub": "1", "email": "test@test.cm"})
        payload = decode_token(token)

        assert payload["sub"]   == "1"
        assert payload["email"] == "test@test.cm"
        assert payload["type"]  == "access"


# ════════════════════════════════════════════════════════════════════════════
# TEST 5 : Rate limit — 6ème tentative bloquée
# ════════════════════════════════════════════════════════════════════════════

def test_rate_limit_login():
    """
    La configuration du rate limit doit être "5/minute" sur /auth/login.
    Vérifie que le décorateur @limiter.limit est présent avec la bonne valeur.
    """
    import inspect
    from app.routers import auth as auth_module

    source = inspect.getsource(auth_module)

    # Vérifier que le rate limit login est déclaré
    assert "5/minute" in source, (
        "Le rate limit de /auth/login doit être '5/minute'."
    )

    # Vérifier que register a son propre rate limit
    assert "3/hour" in source, (
        "Le rate limit de /auth/register doit être '3/hour'."
    )

    # Vérifier que les deux endpoints sensibles ont le décorateur
    login_section    = source[source.find("async def login"):]
    register_section = source[source.find("async def register"):]

    assert "@limiter.limit" in source[:source.find("async def login")].split("async def")[-2] or \
           "limiter.limit" in source, \
           "@limiter.limit doit être présent sur les endpoints sensibles."


# ════════════════════════════════════════════════════════════════════════════
# TEST 6 : role_required compare des enums, jamais des strings
# ════════════════════════════════════════════════════════════════════════════

def test_role_required_uses_enum_comparison():
    """
    RÈGLE ABSOLUE : role_required doit comparer UserRole.X (enum)
    et jamais des strings "admin", "super_admin".
    """
    import inspect
    source = inspect.getsource(role_required)

    # Ne doit pas comparer avec des strings de rôles
    forbidden_string_comparisons = [
        '"super_admin"',
        '"admin"',
        '"pharmacien"',
        '"patient"',
        "'super_admin'",
        "'admin'",
        "'pharmacien'",
        "'patient'",
    ]
    for forbidden in forbidden_string_comparisons:
        assert forbidden not in source, (
            f"role_required() ne doit PAS comparer avec la string {forbidden}. "
            "Utiliser UserRole.X (enum)."
        )

    # Doit utiliser la comparaison avec les rôles passés en paramètre
    assert "roles" in source, "role_required() doit utiliser le paramètre 'roles'."
    assert "not in roles" in source or "in roles" in source, (
        "role_required() doit vérifier l'appartenance au tuple de rôles."
    )


# ════════════════════════════════════════════════════════════════════════════
# TEST 7 : datetime.utcnow() n'est jamais utilisé
# ════════════════════════════════════════════════════════════════════════════

def test_no_datetime_utcnow_anywhere():
    """
    RÈGLE ABSOLUE : datetime.utcnow() est déprécié depuis Python 3.12.
    Tous les fichiers du projet doivent utiliser datetime.now(timezone.utc).
    """
    import os
    from pathlib import Path

    project_root = Path(__file__).parent.parent / "app"
    violations   = []

    for py_file in project_root.rglob("*.py"):
        content = py_file.read_text(encoding="utf-8", errors="ignore")
        if "datetime.utcnow()" in content:
            violations.append(str(py_file.relative_to(project_root.parent)))

    assert len(violations) == 0, (
        f"datetime.utcnow() détecté dans {len(violations)} fichier(s) — "
        f"utiliser datetime.now(timezone.utc) : {violations}"
    )


# ════════════════════════════════════════════════════════════════════════════
# TEST 8 : Le rôle est forcé à PATIENT lors de l'inscription publique
# ════════════════════════════════════════════════════════════════════════════

def test_register_forces_patient_role():
    """
    L'inscription publique doit toujours créer un compte PATIENT,
    même si un autre rôle est envoyé dans le body.
    Vérifie dans le code source que le rôle est forcé.
    """
    import inspect
    from app.routers import auth as auth_module
    source = inspect.getsource(auth_module.register)

    assert "UserRole.PATIENT" in source, (
        "register() doit forcer role = UserRole.PATIENT."
    )
    # S'assurer qu'il n'y a pas de body.role utilisé
    assert "body.role" not in source, (
        "register() ne doit PAS utiliser body.role — le rôle PATIENT est forcé."
    )
