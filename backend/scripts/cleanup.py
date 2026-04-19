#!/usr/bin/env python3
# ============================================================
# PharmaGeo CM — Nettoyage automatique (cron quotidien)
# Fichier    : backend/scripts/cleanup.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Usage      : python scripts/cleanup.py
#              Cron : 0 3 * * * /usr/bin/python3 /opt/pharmageo/backend/scripts/cleanup.py
# ============================================================

from __future__ import annotations

import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dotenv import load_dotenv
from loguru import logger
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# ── Chargement environnement ──────────────────────────────────────────────
load_dotenv(Path(__file__).parent.parent / ".env")

DATABASE_URL = os.getenv("DATABASE_URL", "")
LOG_DIR      = Path(os.getenv("LOG_DIR", "logs"))

# ── Logger ────────────────────────────────────────────────────────────────
LOG_DIR.mkdir(parents=True, exist_ok=True)
logger.remove()
logger.add(sys.stdout,
           format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level}</level> | {message}")
logger.add(
    LOG_DIR / "cleanup_{time:YYYY-MM-DD}.log",
    rotation="00:00", retention="30 days", compression="gz",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}",
)

# ── Session SQLAlchemy légère (pas de modèles) ────────────────────────────
def _get_session():
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL non définie.")
    engine = create_engine(DATABASE_URL, pool_pre_ping=True)
    Session = sessionmaker(bind=engine)
    return Session()


# ════════════════════════════════════════════════════════════════════════════
# Tâche 1 : Supprimer search_logs > 90 jours
# ════════════════════════════════════════════════════════════════════════════

def purge_search_logs(db) -> int:
    """Supprime les search_logs de plus de 90 jours."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=90)
    result = db.execute(
        text("DELETE FROM search_logs WHERE created_at < :cutoff"),
        {"cutoff": cutoff},
    )
    count = result.rowcount
    logger.info(f"[search_logs] {count} entrée(s) supprimée(s) (> 90j).")
    return count


# ════════════════════════════════════════════════════════════════════════════
# Tâche 2 : Supprimer refresh_tokens expirés et révoqués > 30 jours
# ════════════════════════════════════════════════════════════════════════════

def purge_refresh_tokens(db) -> int:
    """Supprime les refresh_tokens expirés ET révoqués de plus de 30 jours."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=30)
    result = db.execute(
        text("""
            DELETE FROM refresh_tokens
            WHERE is_revoked = TRUE
              AND expires_at < :cutoff
        """),
        {"cutoff": cutoff},
    )
    count = result.rowcount
    logger.info(f"[refresh_tokens] {count} token(s) révoqué(s)/expiré(s) supprimé(s) (> 30j).")
    return count


# ════════════════════════════════════════════════════════════════════════════
# Tâche 3 : Supprimer password_reset_tokens utilisés > 7 jours
# ════════════════════════════════════════════════════════════════════════════

def purge_password_reset_tokens(db) -> int:
    """Supprime les tokens de reset utilisés de plus de 7 jours."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=7)
    result = db.execute(
        text("""
            DELETE FROM password_reset_tokens
            WHERE is_used = TRUE
              AND created_at < :cutoff
        """),
        {"cutoff": cutoff},
    )
    count = result.rowcount
    logger.info(f"[password_reset_tokens] {count} token(s) utilisé(s) supprimé(s) (> 7j).")
    return count


# ════════════════════════════════════════════════════════════════════════════
# Tâche 4 : Flagguer les stocks non mis à jour > 72h
# ════════════════════════════════════════════════════════════════════════════

def flag_stale_stocks(db) -> int:
    """
    Crée une alerte stock_alerts pour les stocks dont updated_at > 72h.
    Évite les doublons : ne flaggue pas si une alerte récente existe déjà.
    """
    cutoff = datetime.now(timezone.utc) - timedelta(hours=72)
    now    = datetime.now(timezone.utc)

    # Récupérer les stocks périmés sans alerte récente (< 24h)
    stale = db.execute(
        text("""
            SELECT ps.id, ps.pharmacy_id, ps.medication_id, ps.quantity, ps.updated_at
            FROM pharmacy_stocks ps
            WHERE ps.updated_at < :cutoff
              AND ps.deleted_at IS NULL
              AND NOT EXISTS (
                  SELECT 1 FROM stock_alerts sa
                  WHERE sa.pharmacy_id  = ps.pharmacy_id
                    AND sa.medication_id = ps.medication_id
                    AND sa.created_at   > DATE_SUB(NOW(), INTERVAL 24 HOUR)
              )
        """),
        {"cutoff": cutoff},
    ).fetchall()

    count = 0
    for row in stale:
        hours_stale = int((now - row.updated_at.replace(tzinfo=timezone.utc)).total_seconds() / 3600)
        db.execute(
            text("""
                INSERT INTO stock_alerts (pharmacy_id, medication_id, alert_type, message, is_read)
                VALUES (:pharmacy_id, :medication_id, 'low_stock', :message, FALSE)
            """),
            {
                "pharmacy_id":   row.pharmacy_id,
                "medication_id": row.medication_id,
                "message": (
                    f"Stock non mis à jour depuis {hours_stale}h "
                    f"(dernière MAJ : {row.updated_at.strftime('%d/%m/%Y %H:%M')}). "
                    f"Veuillez vérifier la disponibilité réelle."
                ),
            },
        )
        count += 1

    logger.info(f"[stocks] {count} stock(s) périmé(s) flaggué(s) (> 72h sans mise à jour).")
    return count


# ════════════════════════════════════════════════════════════════════════════
# Tâche 5 : Détecter et flagguer data_error_reports si >= 3 sur même stock
# ════════════════════════════════════════════════════════════════════════════

def flag_error_reports(db) -> int:
    """
    Flaggue auto_flagged = TRUE sur les pharmacy_stocks
    qui ont >= 3 data_error_reports en statut 'pending'.
    """
    result = db.execute(
        text("""
            UPDATE data_error_reports
            SET auto_flagged = TRUE
            WHERE status = 'pending'
              AND auto_flagged = FALSE
              AND (pharmacy_id, medication_id) IN (
                  SELECT pharmacy_id, medication_id
                  FROM data_error_reports
                  WHERE status = 'pending'
                  GROUP BY pharmacy_id, medication_id
                  HAVING COUNT(*) >= 3
              )
        """),
    )
    count = result.rowcount
    if count:
        logger.warning(
            f"[data_error_reports] {count} signalement(s) auto-flaggué(s) "
            f"(>= 3 reports sur même stock)."
        )
    else:
        logger.info("[data_error_reports] Aucun nouveau signalement à flagguer.")
    return count


# ════════════════════════════════════════════════════════════════════════════
# Tâche 6 : Déverrouiller les comptes dont locked_until est dépassé
# ════════════════════════════════════════════════════════════════════════════

def unlock_expired_accounts(db) -> int:
    """
    Réinitialise locked_until et failed_login_count pour les comptes
    dont le verrouillage brute-force est expiré.
    """
    now = datetime.now(timezone.utc)
    result = db.execute(
        text("""
            UPDATE users
            SET locked_until        = NULL,
                failed_login_count  = 0,
                updated_at          = :now
            WHERE locked_until IS NOT NULL
              AND locked_until < :now
              AND deleted_at IS NULL
        """),
        {"now": now},
    )
    count = result.rowcount
    if count:
        logger.info(f"[users] {count} compte(s) déverrouillé(s) automatiquement.")
    else:
        logger.info("[users] Aucun compte à déverrouiller.")
    return count


# ════════════════════════════════════════════════════════════════════════════
# Point d'entrée
# ════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    logger.info("=" * 60)
    logger.info("PharmaGeo CM — Cleanup quotidien — Nathanael Ketsiam")
    logger.info(f"Démarrage : {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')} UTC")
    logger.info("=" * 60)

    try:
        db = _get_session()

        results = {
            "search_logs_deleted":         purge_search_logs(db),
            "refresh_tokens_deleted":      purge_refresh_tokens(db),
            "reset_tokens_deleted":        purge_password_reset_tokens(db),
            "stale_stocks_flagged":        flag_stale_stocks(db),
            "error_reports_auto_flagged":  flag_error_reports(db),
            "accounts_unlocked":           unlock_expired_accounts(db),
        }

        db.commit()

        logger.info("=" * 60)
        logger.success("Cleanup terminé avec succès.")
        for key, val in results.items():
            logger.info(f"  {key}: {val}")
        logger.info("=" * 60)

        sys.exit(0)

    except Exception as e:
        logger.exception(f"Erreur critique pendant le cleanup : {e}")
        try:
            db.rollback()
        except Exception:
            pass
        sys.exit(1)

    finally:
        try:
            db.close()
        except Exception:
            pass
