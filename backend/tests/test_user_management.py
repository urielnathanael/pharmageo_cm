# ============================================================
# PharmaGeo CM — Tests : gestion des utilisateurs
# Fichier    : backend/tests/test_user_management.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# ============================================================

from __future__ import annotations

import io
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pytest

from app.models.user import User, UserRole
from app.services import user_management_service as svc


# ════════════════════════════════════════════════════════════════════════════
# Fixtures
# ════════════════════════════════════════════════════════════════════════════

def _make_user(
    id_: int = 1,
    email: str = "user@test.cm",
    role: UserRole = UserRole.PATIENT,
    is_active: bool = True,
    is_blacklisted: bool = False,
    deleted_at=None,
) -> User:
    u = User()
    u.id               = id_
    u.email            = email
    u.first_name       = "Jean"
    u.last_name        = "Fotso"
    u.phone            = "+237655000001"
    u.password_hash    = "$2b$12$fakehash"
    u.role             = role
    u.is_active        = is_active
    u.is_blacklisted   = is_blacklisted
    u.is_verified      = False
    u.blacklist_reason = None
    u.blacklisted_at   = None
    u.blacklisted_by   = None
    u.deleted_at       = deleted_at
    u.created_at       = datetime.now(timezone.utc)
    u.login_count      = 0
    u.failed_login_count = 0
    u.locked_until     = None
    u.last_login_at    = None
    u.last_login_ip    = None
    u.avatar_url       = None
    u.accepted_terms_at= datetime.now(timezone.utc)
    return u


def _make_db(target_user: User | None = None) -> MagicMock:
    """Fabrique un faux db SQLAlchemy."""
    db = MagicMock()
    q  = MagicMock()
    q.filter.return_value = q
    q.first.return_value  = target_user
    q.count.return_value  = 0
    q.all.return_value    = []
    q.offset.return_value = q
    q.limit.return_value  = q
    q.order_by.return_value = q
    db.query.return_value = q
    db.add    = MagicMock()
    db.flush  = MagicMock()
    db.commit = MagicMock()
    db.refresh= MagicMock()
    return db


# ════════════════════════════════════════════════════════════════════════════
# TEST 1 : Pas de suppression physique
# ════════════════════════════════════════════════════════════════════════════

def test_cannot_delete_user_physically():
    """
    RÈGLE ABSOLUE : db.delete() ne doit jamais être appelé
    dans user_management_service.
    """
    import inspect
    source = inspect.getsource(svc)
    assert "db.delete(" not in source, (
        "VIOLATION : db.delete() détecté dans user_management_service.py — "
        "utiliser soft_delete() uniquement."
    )


# ════════════════════════════════════════════════════════════════════════════
# TEST 2 : Un utilisateur désactivé ne peut plus se connecter
# ════════════════════════════════════════════════════════════════════════════

def test_deactivate_user_blocks_login():
    """deactivate_user() positionne is_active = False."""
    actor  = _make_user(1, "admin@test.cm", UserRole.ADMIN)
    target = _make_user(2, "patient@test.cm", UserRole.PATIENT, is_active=True)
    db     = _make_db(target)

    with patch("app.services.user_management_service.audit_service.log_action"), \
         patch("app.services.user_management_service.connection_log_service.log_account_unlocked"), \
         patch("app.services.user_management_service._revoke_all_tokens"):
        svc.deactivate_user(db, actor, target.id, reason="Test désactivation")

    assert target.is_active is False, "is_active doit être False après désactivation."


# ════════════════════════════════════════════════════════════════════════════
# TEST 3 : La blacklist révoque tous les tokens
# ════════════════════════════════════════════════════════════════════════════

def test_blacklist_revokes_all_tokens():
    """blacklist_user() doit appeler _revoke_all_tokens()."""
    actor  = _make_user(1, "admin@test.cm", UserRole.ADMIN)
    target = _make_user(2, "patient@test.cm", UserRole.PATIENT)
    db     = _make_db(target)

    revoke_called = []

    def fake_revoke(db_, user_):
        revoke_called.append(user_.id)

    with patch("app.services.user_management_service.audit_service.log_action"), \
         patch("app.services.user_management_service._revoke_all_tokens", side_effect=fake_revoke):
        svc.blacklist_user(db, actor, target.id, reason="Fraude détectée")

    assert len(revoke_called) == 1, "_revoke_all_tokens() doit être appelé exactement 1 fois."
    assert revoke_called[0] == target.id


# ════════════════════════════════════════════════════════════════════════════
# TEST 4 : ADMIN ne peut pas désactiver SUPER_ADMIN
# ════════════════════════════════════════════════════════════════════════════

def test_admin_cannot_deactivate_superadmin():
    """La hiérarchie RBAC doit bloquer l'action d'un ADMIN sur un SUPER_ADMIN."""
    actor       = _make_user(1, "admin@test.cm", UserRole.ADMIN)
    superadmin  = _make_user(2, "super@test.cm", UserRole.SUPER_ADMIN)
    db          = _make_db(superadmin)

    with pytest.raises(PermissionError) as exc_info:
        svc.deactivate_user(db, actor, superadmin.id, reason="Tentative illégale")

    assert "super-administrateur" in str(exc_info.value).lower(), (
        "Le message d'erreur doit mentionner 'super-administrateur'."
    )


# ════════════════════════════════════════════════════════════════════════════
# TEST 5 : Recherche insensible à la casse
# ════════════════════════════════════════════════════════════════════════════

def test_user_search_case_insensitive():
    """
    search_users() utilise func.lower() pour la comparaison LIKE.
    Vérifie que la requête applique func.lower des deux côtés.
    """
    import inspect
    source = inspect.getsource(svc.search_users)
    assert "func.lower" in source, (
        "search_users() doit utiliser func.lower() pour une recherche insensible à la casse."
    )
    # Vérifier que lower est appliqué des deux côtés
    lower_count = source.count("func.lower")
    assert lower_count >= 2, (
        f"func.lower doit apparaître au moins 2 fois (colonne ET pattern). Trouvé : {lower_count}"
    )


# ════════════════════════════════════════════════════════════════════════════
# TEST 6 : Export PDF contient "Nathanael Ketsiam"
# ════════════════════════════════════════════════════════════════════════════

def test_export_pdf_contains_author():
    """Le PDF exporté doit contenir 'Nathanael Ketsiam' (métadonnées + pied de page)."""
    actor = _make_user(1, "admin@test.cm", UserRole.ADMIN)
    actor.first_name = "Marie"
    actor.last_name  = "Ngono"

    db = _make_db()
    db.query.return_value.filter.return_value.order_by.return_value.all.return_value = []

    pdf_bytes = svc.export_users_pdf(db=db, actor=actor, filters={})

    assert isinstance(pdf_bytes, bytes), "export_users_pdf() doit retourner des bytes."
    assert len(pdf_bytes) > 100, "Le PDF ne doit pas être vide."

    # Vérifier que le nom est dans le contenu texte du PDF
    pdf_text = pdf_bytes.decode("latin-1", errors="replace")
    assert "Nathanael Ketsiam" in pdf_text, (
        "Le PDF doit contenir 'Nathanael Ketsiam' dans son contenu ou ses métadonnées."
    )


# ════════════════════════════════════════════════════════════════════════════
# TEST 7 : Chaque action crée un audit log
# ════════════════════════════════════════════════════════════════════════════

def test_audit_log_created_on_every_action():
    """
    Vérifie que audit_service.log_action() est appelé dans
    chaque fonction sensible de user_management_service.
    """
    import inspect
    source = inspect.getsource(svc)

    # Fonctions sensibles qui DOIVENT logger
    functions_requiring_audit = [
        "def create_user",
        "def update_user",
        "def activate_user",
        "def deactivate_user",
        "def blacklist_user",
        "def unblacklist_user",
        "def admin_reset_password",
    ]

    # Pour chaque fonction, vérifier qu'elle contient un appel à audit_service.log_action
    lines = source.split("\n")
    for func_def in functions_requiring_audit:
        # Trouver le début de la fonction
        start_idx = None
        for i, line in enumerate(lines):
            if func_def in line:
                start_idx = i
                break

        assert start_idx is not None, f"Fonction '{func_def}' introuvable dans le service."

        # Chercher log_action dans le corps de la fonction (jusqu'à la prochaine def)
        func_body = []
        for line in lines[start_idx + 1:]:
            if line.strip().startswith("def ") and line.strip() != "":
                break
            func_body.append(line)

        func_source = "\n".join(func_body)
        assert "audit_service.log_action" in func_source, (
            f"'{func_def}' doit appeler audit_service.log_action()."
        )
