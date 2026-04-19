# ============================================================
# PharmaGeo CM — Service d'email (dev/mock)
# Fichier    : backend/app/services/email_service.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# ============================================================

from loguru import logger
from app.core.config import settings

class EmailService:
    @staticmethod
    async def send_verification_email(to_email: str, first_name: str, token: str):
        """Mock d'envoi d'email de vérification."""
        verification_url = f"{settings.FRONTEND_URL}/verify-email?token={token}"
        message = (
            f"Bonjour {first_name},\n\n"
            f"Merci de vous être inscrit sur PharmaGeo CM. "
            f"Veuillez cliquer sur le lien suivant pour vérifier votre email :\n"
            f"{verification_url}"
        )
        logger.info(f"[EMAIL/mock] Envoi email de vérification à {to_email} :\n{message}")
        return True

    @staticmethod
    async def send_reset_password_email(to_email: str, first_name: str, token: str):
        """Mock d'envoi d'email de réinitialisation de mot de passe."""
        reset_url = f"{settings.FRONTEND_URL}/reset-password?token={token}"
        message = (
            f"Bonjour {first_name},\n\n"
            f"Vous avez demandé la réinitialisation de votre mot de passe. "
            f"Cliquez sur le lien suivant pour choisir un nouveau mot de passe :\n"
            f"{reset_url}"
        )
        logger.info(f"[EMAIL/mock] Envoi email de reset à {to_email} :\n{message}")
        return True
