# ============================================================
# PharmaGeo CM — Configuration pytest
# Fichier    : backend/tests/conftest.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# ============================================================

import os
import sys
from pathlib import Path

# Ajouter le dossier backend au PYTHONPATH
sys.path.insert(0, str(Path(__file__).parent.parent))

# Variables d'environnement minimales pour les tests
os.environ.setdefault("JWT_SECRET_KEY", "test_secret_key_minimum_64_chars_pharmageo_cm_2026_ok!")
os.environ.setdefault("DATABASE_URL",   "mysql+pymysql://root:@localhost:3306/pharmageo_test?charset=utf8mb4")
os.environ.setdefault("NOTIFICATION_CHANNEL", "console")
os.environ.setdefault("MAX_LOGIN_ATTEMPTS",   "5")
os.environ.setdefault("LOCKOUT_DURATION_MINUTES", "15")
os.environ.setdefault("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
os.environ.setdefault("REFRESH_TOKEN_EXPIRE_DAYS",   "7")
os.environ.setdefault("FRONTEND_URL", "http://localhost:4200")
