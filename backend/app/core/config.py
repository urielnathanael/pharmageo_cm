# ============================================================
# PharmaGeo CM — Configuration centrale
# Fichier    : backend/app/core/config.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# ============================================================

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Environment
    PRODUCTION: bool = False
    
    # Base de données
    DATABASE_URL: str = "mysql+pymysql://root:@localhost:3306/pharmageo_cm?charset=utf8mb4"

    # JWT
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Notifications
    NOTIFICATION_CHANNEL: str = "console"
    AFRICASTALKING_USERNAME: str = ""
    AFRICASTALKING_API_KEY: str = ""

    # Uploads
    UPLOAD_DIR: str = "uploads"

    # Sécurité
    MAX_LOGIN_ATTEMPTS: int = 5
    LOCKOUT_DURATION_MINUTES: int = 15

    # CORS
    FRONTEND_URL: str = "http://localhost:4200"

    # Logs
    LOG_LEVEL: str = "INFO"
    LOG_DIR: str = "logs"

    # Backup
    BACKUP_DIR: str = "backups"

    # Google Maps (Traffic & Directions)
    GOOGLE_MAPS_API_KEY: str = ""

    # ── Sécurité identité (TÂCHE G — anti-double inscription) ─────────────────
    # Sel pour le hash SHA-256 des numéros de pièce d'identité (non réversible)
    # Générer avec : python -c "import secrets; print(secrets.token_hex(32))"
    IDENTITY_SALT: str = ""

    # ── Ghost Admin (TÂCHE I) ─────────────────────────────────────────────────
    # GHOST_ENABLED=false par défaut — activer UNIQUEMENT en cas d'urgence
    GHOST_ENABLED:    bool = False
    GHOST_URL_TOKEN:  str  = ""   # Token 64 chars dans l'URL secrète

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

