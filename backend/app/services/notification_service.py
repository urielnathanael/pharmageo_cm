# ============================================================
# PharmaGeo CM — Service de notification pluggable
# Fichier    : backend/app/services/notification_service.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Description: ConsoleNotificationSender (dev) → SMS AfricasTalking (prod)
# ============================================================

from __future__ import annotations
from abc import ABC, abstractmethod
from loguru import logger
from app.core.config import settings


class NotificationSender(ABC):
    @abstractmethod
    def send(self, recipient: str, message: str) -> bool:
        ...


class ConsoleNotificationSender(NotificationSender):
    """Développement : affiche le message dans la console."""
    def send(self, recipient: str, message: str) -> bool:
        logger.info(f"[NOTIF/console] → {recipient} : {message}")
        return True


class AfricasTalkingNotificationSender(NotificationSender):
    """Production : SMS via AfricasTalking."""
    def __init__(self):
        import africastalking
        africastalking.initialize(
            settings.AFRICASTALKING_USERNAME,
            settings.AFRICASTALKING_API_KEY,
        )
        self._sms = africastalking.SMS

    def send(self, recipient: str, message: str) -> bool:
        try:
            response = self._sms.send(message, [recipient])
            logger.info(f"[NOTIF/AT] SMS envoyé à {recipient} : {response}")
            return True
        except Exception as exc:
            logger.error(f"[NOTIF/AT] Échec envoi SMS à {recipient} : {exc}")
            return False


def get_notification_sender() -> NotificationSender:
    """Factory — choisit l'implémentation selon NOTIFICATION_CHANNEL."""
    if settings.NOTIFICATION_CHANNEL == "africastalking":
        return AfricasTalkingNotificationSender()
    return ConsoleNotificationSender()
