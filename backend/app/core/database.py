# ============================================================
# PharmaGeo CM — Base de données SQLAlchemy + Logger Loguru
# Fichier    : backend/app/core/database.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# ============================================================

import os
from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from loguru import logger

from app.core.config import settings

# ── Sync Engine (pour scripts, Alembic) ───────────────────────────────────────
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=3600,
    pool_size=10,
    max_overflow=20,
    echo=False,
)

# ── Async Engine (pour FastAPI) ───────────────────────────────────────────────
# Convertit mysql+pymysql → mysql+aiomysql de manière sécurisée
if settings.DATABASE_URL.startswith("mysql+pymysql://"):
    _async_url = settings.DATABASE_URL.replace("mysql+pymysql://", "mysql+aiomysql://", 1)
elif settings.DATABASE_URL.startswith("mysql://"):
    _async_url = settings.DATABASE_URL.replace("mysql://", "mysql+aiomysql://", 1)
else:
    _async_url = settings.DATABASE_URL

async_engine = create_async_engine(
    _async_url,
    pool_pre_ping=True,
    pool_recycle=3600,
    pool_size=10,
    max_overflow=20,
    echo=False,
)

# ── Sessions ──────────────────────────────────────────────────────────────────
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    pass


def get_db():
    """Dépendance FastAPI sync — fournit une session DB et la ferme proprement."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


async def get_async_session() -> AsyncSession:
    """Dépendance FastAPI async — utilisée par les routers async."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


# ── Loguru — configuration globale ───────────────────────────────────────────
def setup_logger() -> None:
    """Configure Loguru avec rotation et rétention."""
    log_dir = settings.LOG_DIR
    os.makedirs(log_dir, exist_ok=True)

    logger.remove()  # supprimer le handler par défaut

    # Console
    logger.add(
        sink=lambda msg: print(msg, end=""),
        level=settings.LOG_LEVEL,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
               "<level>{level: <8}</level> | "
               "<cyan>{name}</cyan>:<cyan>{line}</cyan> — <level>{message}</level>",
        colorize=True,
    )

    # Fichier général (rotation quotidienne, rétention 30j)
    logger.add(
        f"{log_dir}/pharmageo_{{time:YYYY-MM-DD}}.log",
        level=settings.LOG_LEVEL,
        rotation="00:00",
        retention="30 days",
        compression="gz",
        encoding="utf-8",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{line} — {message}",
    )

    # Fichier erreurs uniquement (rétention 90j)
    logger.add(
        f"{log_dir}/errors_{{time:YYYY-MM-DD}}.log",
        level="ERROR",
        rotation="00:00",
        retention="90 days",
        compression="gz",
        encoding="utf-8",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{line} — {message}",
    )

    logger.info("PharmaGeo CM — Logger Loguru initialisé.")
