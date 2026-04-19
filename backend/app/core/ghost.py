# ============================================================
# PharmaGeo CM — Ghost Admin (Compte d'urgence fantôme)
# Fichier    : backend/app/core/ghost.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
#
# ⚠️  FICHIER ULTRA-SENSIBLE ⚠️
# Ce module implémente le mécanisme de connexion d'urgence (break-glass account).
# Conformité : pharmafind_structure.md PARTIE 3
#
# RÈGLES ABSOLUES :
# 1. Le ghost admin ne peut JAMAIS être utilisé pour des opérations ordinaires
# 2. Toute connexion déclenche un log ISOLÉ + alerte email aux fondateurs
# 3. La session est limitée à 30 minutes, non extensible
# 4. Les credentials ne sont JAMAIS dans le code — .env uniquement
# 5. Après chaque utilisation, les credentials DOIVENT être régénérés
# 6. Le ghost admin N'APPARAÎT PAS dans la table users ordinaire
# ============================================================

from __future__ import annotations

import logging
import os
from datetime import datetime, timezone

from passlib.context import CryptContext

_ghost_logger = logging.getLogger("ghost_access")
_ghost_logger.setLevel(logging.CRITICAL)

_log_dir = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "logs"
)
os.makedirs(_log_dir, exist_ok=True)

_handler = logging.FileHandler(os.path.join(_log_dir, "ghost_access.log"))
_handler.setFormatter(logging.Formatter(
    "[%(asctime)s] GHOST ACCESS — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S UTC"
))
_ghost_logger.addHandler(_handler)

_pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")


def authentifier_ghost(
    url_token:  str,
    password:   str,
    totp_code:  str,
    ip_address: str,
) -> bool:
    """
    Authentification Ghost Admin — 3 facteurs obligatoires :
    1. Token dans l'URL (connu uniquement des développeurs fondateurs)
    2. Mot de passe ghost (bcrypt — stocké en .env via GHOST_PASSWORD_HASH)
    3. Code TOTP (seed stockée hors serveur — GHOST_TOTP_SECRET en .env)

    Retourne False sur TOUT échec — ne révèle jamais la cause précise.
    """
    from app.core.config import settings

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    # ── Facteur 1 : URL token ─────────────────────────────────────────────────
    if not settings.GHOST_URL_TOKEN or url_token != settings.GHOST_URL_TOKEN:
        _ghost_logger.critical(
            f"TENTATIVE URL token invalide | IP={ip_address} | {now}"
        )
        return False

    # ── Facteur 2 : Mot de passe ghost ───────────────────────────────────────
    ghost_pw_hash = os.environ.get("GHOST_PASSWORD_HASH", "")
    if not ghost_pw_hash:
        _ghost_logger.critical(
            f"GHOST_PASSWORD_HASH non configuré | IP={ip_address} | {now}"
        )
        return False

    try:
        if not _pwd_ctx.verify(password, ghost_pw_hash):
            _ghost_logger.critical(
                f"MOT DE PASSE INVALIDE | IP={ip_address} | {now}"
            )
            return False
    except Exception:
        return False

    # ── Facteur 3 : TOTP ─────────────────────────────────────────────────────
    ghost_totp_secret = os.environ.get("GHOST_TOTP_SECRET", "")
    if not ghost_totp_secret:
        _ghost_logger.critical(
            f"GHOST_TOTP_SECRET non configuré | IP={ip_address} | {now}"
        )
        return False

    try:
        import pyotp
        totp = pyotp.TOTP(ghost_totp_secret)
        if not totp.verify(totp_code, valid_window=1):
            _ghost_logger.critical(
                f"TOTP INVALIDE | IP={ip_address} | {now}"
            )
            return False
    except Exception:
        return False

    # ── SUCCÈS — Log critique + alerte ───────────────────────────────────────
    _ghost_logger.critical(
        f"✅ CONNEXION RÉUSSIE | IP={ip_address} | {now} | "
        f"SESSION MAX 30 MINUTES"
    )

    # Alerte email aux fondateurs (si ADMIN_EMAIL configuré)
    try:
        _envoyer_alerte_fondateurs(ip_address, now)
    except Exception:
        pass  # Ne jamais planter l'auth si l'alerte échoue

    return True


def _envoyer_alerte_fondateurs(ip_address: str, timestamp: str) -> None:
    """
    Envoie une alerte email aux fondateurs lors d'une connexion Ghost Admin.
    Utilise le canal de notification configuré dans .env.
    """
    from app.services.notification_service import get_notification_sender
    from app.core.config import settings

    admin_email = getattr(settings, "ADMIN_EMAIL", "")
    if not admin_email:
        return

    get_notification_sender().send(
        recipient = admin_email,
        message   = (
            f"⚠️ ALERTE CRITIQUE PharmaGeo CM : "
            f"Connexion Ghost Admin depuis {ip_address} à {timestamp}. "
            f"Si vous n'êtes pas à l'origine de cette connexion, "
            f"agissez immédiatement."
        ),
    )


def creer_session_ghost(ip_address: str) -> dict:
    """
    Crée un access token Ghost Admin limité à 30 minutes.
    Ce token donne un accès total mais est tracé dans ghost_access.log.
    """
    from app.utils.rate_limiter import create_access_token as _cat
    from datetime import timedelta

    token = _cat({
        "sub":   "ghost",
        "email": "ghost@pharmafind.internal",
        "role":  "super_admin",
        "ghost": True,
    })

    _ghost_logger.critical(
        f"SESSION GHOST CRÉÉE | IP={ip_address} | "
        f"Expiration : 30 min"
    )

    return {
        "access_token": token,
        "expires_in":   30 * 60,
        "warning":      "Session Ghost Admin. 30 minutes. Chaque action est loggée.",
    }
