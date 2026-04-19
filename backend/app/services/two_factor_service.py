# ============================================================
# PharmaGeo CM — Service 2FA TOTP
# Fichier    : backend/app/services/two_factor_service.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Description: Gestion du 2FA TOTP (Google Authenticator) pour
#              les admins et pharmaciens.
#              Conformité : pharmafind_python_angular.md § 1.5
# RÈGLE 6 skills : 2FA (pyotp) obligatoire pour pharmacies et admins
# ============================================================

from __future__ import annotations

import base64
import json
import secrets
from datetime import datetime, timezone

import pyotp
from cryptography.fernet import Fernet
from loguru import logger
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.models import User, UserRole

# Contexte bcrypt pour les codes de secours
_backup_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ── Chiffrement symétrique pour le secret TOTP ───────────────────────────────

def _get_fernet() -> Fernet:
    """
    Crée une instance Fernet à partir de la JWT_SECRET_KEY.
    Le secret TOTP est chiffré en base — jamais stocké en clair.
    """
    key_bytes = settings.JWT_SECRET_KEY.encode()[:32]
    # Pad/truncate à 32 bytes, puis encoder en base64 URL-safe
    padded = key_bytes.ljust(32, b'0')[:32]
    fernet_key = base64.urlsafe_b64encode(padded)
    return Fernet(fernet_key)


def _chiffrer_secret(secret: str) -> str:
    return _get_fernet().encrypt(secret.encode()).decode()


def _dechiffrer_secret(secret_chiffre: str) -> str:
    return _get_fernet().decrypt(secret_chiffre.encode()).decode()


# ── API publique ──────────────────────────────────────────────────────────────

def generer_secret_totp() -> str:
    """Génère un nouveau secret TOTP aléatoire (base32)."""
    return pyotp.random_base32()


def get_totp_uri(user: User, secret_clair: str) -> str:
    """
    Retourne l'URI otpauth:// pour QR code (Google Authenticator).
    Format : otpauth://totp/PharmaGeo%20CM:email?secret=XXX&issuer=PharmaGeo%20CM
    """
    totp = pyotp.TOTP(secret_clair)
    return totp.provisioning_uri(
        name=user.email,
        issuer_name="PharmaGeo CM",
    )


def verifier_totp(user: User, code: str) -> bool:
    """
    Vérifie un code TOTP à 6 chiffres.
    valid_window=1 : accepte le code de la fenêtre précédente et suivante (±30s).
    Retourne False si 2FA non activé pour cet utilisateur.
    """
    if not user.two_fa_enabled or not user.totp_secret:
        return False
    try:
        secret = _dechiffrer_secret(user.totp_secret)
        totp = pyotp.TOTP(secret)
        return totp.verify(code, valid_window=1)
    except Exception as e:
        logger.error(f"[2FA] Erreur vérification TOTP user_id={user.id}: {e}")
        return False


def activer_2fa(db: Session, user: User, secret_clair: str, code_confirmation: str) -> dict:
    """
    Active le 2FA pour un utilisateur après confirmation du premier code TOTP.

    Processus :
    1. Vérifier que le code TOTP correspond au secret fourni
    2. Générer 8 codes de secours à usage unique
    3. Chiffrer le secret et le stocker en base
    4. Retourner les codes de secours (affichés UNE SEULE FOIS)

    RÈGLE 6 : 2FA obligatoire pour pharmacies et admins.
    """
    # Vérifier le code de confirmation avant activation
    totp = pyotp.TOTP(secret_clair)
    if not totp.verify(code_confirmation, valid_window=1):
        raise ValueError("Code de confirmation incorrect. Vérifiez votre application d'authentification.")

    # Générer 8 codes de secours (backup codes)
    backup_codes_clairs = [secrets.token_hex(4).upper() for _ in range(8)]
    backup_codes_haches = [_backup_ctx.hash(code) for code in backup_codes_clairs]

    # Stocker le secret chiffré et les codes de secours hachés
    user.two_fa_enabled    = True
    user.totp_secret       = _chiffrer_secret(secret_clair)
    user.totp_backup_codes = json.dumps(backup_codes_haches)
    db.flush()

    logger.info(f"[2FA] Activé pour user_id={user.id} email={user.email}")

    return {
        "backup_codes": backup_codes_clairs,  # Afficher UNE SEULE FOIS à l'utilisateur
        "message": "2FA activé. Conservez vos codes de secours en lieu sûr.",
    }


def desactiver_2fa(db: Session, user: User, mot_de_passe: str) -> None:
    """
    Désactive le 2FA après vérification du mot de passe.
    Un log d'audit doit être généré par le router appellant cette fonction.
    """
    from app.core.security import verify_password
    if not verify_password(mot_de_passe, user.password_hash):
        raise ValueError("Mot de passe incorrect.")

    user.two_fa_enabled    = False
    user.totp_secret       = None
    user.totp_backup_codes = None
    db.flush()

    logger.warning(f"[2FA] Désactivé pour user_id={user.id} email={user.email}")


def verifier_backup_code(db: Session, user: User, code_saisi: str) -> bool:
    """
    Vérifie et consomme un code de secours TOTP.
    Chaque code ne peut être utilisé qu'une seule fois.
    """
    if not user.totp_backup_codes:
        return False

    try:
        codes_haches = json.loads(user.totp_backup_codes)
    except (json.JSONDecodeError, TypeError):
        return False

    code_normalise = code_saisi.strip().upper()

    for i, hache in enumerate(codes_haches):
        if _backup_ctx.verify(code_normalise, hache):
            # Consommer le code utilisé (remplacer par un marqueur)
            codes_haches[i] = "USED"
            user.totp_backup_codes = json.dumps(codes_haches)
            db.flush()
            logger.warning(
                f"[2FA] Code de secours utilisé pour user_id={user.id} "
                f"({sum(1 for c in codes_haches if c != 'USED')} restants)"
            )
            return True

    return False


def is_2fa_requis(user: User) -> bool:
    """
    Retourne True si le 2FA est requis pour ce rôle (admin, super_admin, pharmacien).
    RÈGLE 6 skills : 2FA obligatoire pour pharmacies et admins.
    """
    return user.role in (UserRole.ADMIN, UserRole.SUPER_ADMIN, UserRole.PHARMACIEN)
