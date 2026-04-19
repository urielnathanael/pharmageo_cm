#!/usr/bin/env python3
# ============================================================
# PharmaGeo CM — Backup automatique MySQL
# Fichier    : backend/scripts/backup.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Usage      : python scripts/backup.py
#              Cron : 0 2 * * * /usr/bin/python3 /opt/pharmageo/backend/scripts/backup.py
# ============================================================

from __future__ import annotations

import gzip
import os
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv
from loguru import logger

# ── Chargement .env ───────────────────────────────────────────────────────
load_dotenv(Path(__file__).parent.parent / ".env")

DATABASE_URL    = os.getenv("DATABASE_URL", "")
BACKUP_DIR      = Path(os.getenv("BACKUP_DIR", "backups"))
LOG_DIR         = Path(os.getenv("LOG_DIR", "logs"))
RETENTION_DAYS  = int(os.getenv("BACKUP_RETENTION_DAYS", "7"))

# ── Logger dédié ─────────────────────────────────────────────────────────
LOG_DIR.mkdir(parents=True, exist_ok=True)
logger.remove()
logger.add(sys.stdout,
           format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level}</level> | {message}")
logger.add(
    LOG_DIR / "backup_{time:YYYY-MM-DD}.log",
    rotation="00:00", retention="30 days", compression="gz",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}",
)


# ════════════════════════════════════════════════════════════════════════════
# Parsing DATABASE_URL
# ════════════════════════════════════════════════════════════════════════════

def _parse_db_url(url: str) -> dict:
    """Parse mysql+pymysql://user:pass@host:port/dbname → dict."""
    p = urlparse(url)
    return {
        "host":     p.hostname or "localhost",
        "port":     str(p.port or 3306),
        "user":     p.username or "root",
        "password": p.password or "",
        "database": p.path.lstrip("/").split("?")[0],
    }


# ════════════════════════════════════════════════════════════════════════════
# Backup principal
# ════════════════════════════════════════════════════════════════════════════

def run_backup() -> Path | None:
    """
    Exécute mysqldump + compression gzip.
    Nommage : pharmageo_cm_YYYY-MM-DD_HH-MM.sql.gz
    Retourne le chemin du fichier créé, ou None si échec.
    """
    if not DATABASE_URL:
        logger.error("DATABASE_URL non définie — backup impossible.")
        _notify_failure("DATABASE_URL non définie.")
        return None

    db = _parse_db_url(DATABASE_URL)
    if not db["database"]:
        logger.error("Nom de base introuvable dans DATABASE_URL.")
        _notify_failure("Nom de base introuvable.")
        return None

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    now      = datetime.now(timezone.utc)
    filename = f"pharmageo_cm_{now.strftime('%Y-%m-%d_%H-%M')}.sql"
    sql_path = BACKUP_DIR / filename
    gz_path  = BACKUP_DIR / f"{filename}.gz"

    cmd = [
        "mysqldump",
        f"--host={db['host']}",
        f"--port={db['port']}",
        f"--user={db['user']}",
        "--single-transaction",   # dump cohérent InnoDB sans verrou global
        "--routines",
        "--triggers",
        "--set-charset",
        "--default-character-set=utf8mb4",
        db["database"],
    ]

    env = os.environ.copy()
    if db["password"]:
        env["MYSQL_PWD"] = db["password"]  # éviter --password= dans les logs

    logger.info(f"Démarrage backup → {gz_path.name}")
    try:
        with open(sql_path, "wb") as f:
            result = subprocess.run(
                cmd, stdout=f, stderr=subprocess.PIPE,
                env=env, timeout=600,
            )

        if result.returncode != 0:
            err = result.stderr.decode("utf-8", errors="replace")
            logger.error(f"mysqldump échoué (code {result.returncode}) : {err[:300]}")
            sql_path.unlink(missing_ok=True)
            _notify_failure(f"mysqldump code {result.returncode} : {err[:200]}")
            return None

        # Compression gzip (compresslevel=6 : bon équilibre taille/vitesse)
        with open(sql_path, "rb") as f_in, gzip.open(gz_path, "wb", compresslevel=6) as f_out:
            shutil.copyfileobj(f_in, f_out)
        sql_path.unlink()  # supprimer le .sql brut

        size_mb  = gz_path.stat().st_size / (1024 * 1024)
        duration = (datetime.now(timezone.utc) - now).seconds
        logger.success(f"Backup OK : {gz_path.name} ({size_mb:.2f} MB) en {duration}s")
        return gz_path

    except subprocess.TimeoutExpired:
        logger.error("Backup timeout (600s).")
        sql_path.unlink(missing_ok=True)
        _notify_failure("Backup timeout 600s.")
        return None

    except FileNotFoundError:
        logger.error("mysqldump introuvable — vérifiez l'installation MySQL.")
        _notify_failure("mysqldump introuvable.")
        return None

    except Exception as e:
        logger.exception(f"Erreur inattendue : {e}")
        sql_path.unlink(missing_ok=True)
        _notify_failure(str(e))
        return None


# ════════════════════════════════════════════════════════════════════════════
# Rétention — suppression des backups > RETENTION_DAYS jours
# ════════════════════════════════════════════════════════════════════════════

def cleanup_old_backups() -> int:
    """Supprime les .sql.gz de plus de RETENTION_DAYS jours. Retourne le nb supprimé."""
    if not BACKUP_DIR.exists():
        return 0

    cutoff  = datetime.now(timezone.utc) - timedelta(days=RETENTION_DAYS)
    deleted = 0

    for f in BACKUP_DIR.glob("pharmageo_cm_*.sql.gz"):
        mtime = datetime.fromtimestamp(f.stat().st_mtime, tz=timezone.utc)
        if mtime < cutoff:
            f.unlink()
            deleted += 1
            logger.info(f"Supprimé (expiré) : {f.name}")

    logger.info(f"Rétention : {deleted} backup(s) supprimé(s) (limite {RETENTION_DAYS}j).")
    return deleted


# ════════════════════════════════════════════════════════════════════════════
# Notification d'échec via NotificationSender
# ════════════════════════════════════════════════════════════════════════════

def _notify_failure(reason: str) -> None:
    try:
        sys.path.insert(0, str(Path(__file__).parent.parent))
        from app.services.notification_service import get_notification_sender
        recipient = os.getenv("ADMIN_PHONE", os.getenv("ADMIN_EMAIL", "admin@pharmageo.cm"))
        get_notification_sender().send(
            recipient = recipient,
            message   = (
                f"[PharmaGeo CM] BACKUP ÉCHOUÉ — "
                f"{datetime.now(timezone.utc).strftime('%d/%m/%Y %H:%M')} UTC — "
                f"Raison : {reason}"
            ),
        )
    except Exception as ex:
        logger.error(f"Impossible d'envoyer la notification : {ex}")


# ════════════════════════════════════════════════════════════════════════════
# Point d'entrée
# ════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    logger.info("=" * 60)
    logger.info("PharmaGeo CM — Backup — Nathanael Ketsiam")
    logger.info("=" * 60)

    ok      = run_backup()
    deleted = cleanup_old_backups()

    if ok:
        logger.info(f"Résultat : SUCCESS — {ok.name} — {deleted} ancien(s) purgé(s)")
        sys.exit(0)
    else:
        logger.error("Résultat : FAILURE")
        sys.exit(1)
