# ============================================================
# PharmaGeo CM — Alembic env.py
# Fichier    : backend/alembic/env.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Description: Configure Alembic pour lire DATABASE_URL depuis .env
#              et utiliser les métadonnées SQLAlchemy pour autogenerate
# ============================================================

from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context
import os, sys

# Ajouter le dossier backend au PYTHONPATH pour les imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.config import settings
from app.core.database import Base

# Importer TOUS les modèles pour que Alembic les découvre automatiquement
# Si un modèle n'est pas importé ici, autogenerate ne le détectera pas
from app.models.models import (
    User, Pharmacy, PharmacyStock, Medication,
    AuditLog, ConnectionLog, RefreshToken, PasswordResetToken,
    StockAlert, SearchLog, PharmacyAPIKey, TrafficLog,
    DataErrorReport, Prescription,
    # Nouveaux modèles (Phase 2)
    UserIdentity, ConsentLog, SecurityAlert,
)

# Configuration Alembic
config = context.config

# Lire la configuration de logging depuis alembic.ini
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Utiliser DATABASE_URL depuis .env (priorité sur alembic.ini)
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL)

# Métadonnées des modèles pour autogenerate
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """
    Mode offline : génère le SQL sans connexion à la BDD.
    Utile pour inspecter le SQL avant application.
    Usage : alembic upgrade head --sql
    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,           # Détecter changements de types
        compare_server_default=True, # Détecter changements de valeurs par défaut
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """
    Mode online : se connecte à la BDD et applique les migrations.
    Usage standard : alembic upgrade head
    """
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,           # Détecter changements de types
            compare_server_default=True, # Détecter changements de valeurs par défaut
            # MySQL : ne pas générer DROP TABLE automatiquement en autogenerate
            include_schemas=False,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
