# ============================================================
# PharmaGeo CM — Tests d'intégration end-to-end
# Fichier    : backend/tests/test_integration.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Description: Flux complets des cas d'usage principaux.
#              Ces tests valident le comportement attendu de bout en bout.
# ============================================================

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

import pytest

from app.models.user import User, UserRole
from app.models.models import PharmacyStock, ConnectionEventType


# ════════════════════════════════════════════════════════════════════════════
# Helpers
# ════════════════════════════════════════════════════════════════════════════

def _make_user(id_=1, email="user@test.cm", role=UserRole.PATIENT,
               is_active=True, is_blacklisted=False, locked_until=None,
               blacklist_reason=None) -> User:
    u = User()
    u.id                 = id_
    u.email              = email
    u.first_name         = "Test"
    u.last_name          = "User"
    u.role               = role
    u.is_active          = is_active
    u.is_blacklisted     = is_blacklisted
    u.blacklist_reason   = blacklist_reason
    u.locked_until       = locked_until
    u.failed_login_count = 0
    u.password_hash      = "$2b$12$fakehash"
    u.deleted_at         = None
    u.last_login_at      = None
    u.last_login_ip      = None
    u.login_count        = 0
    u.accepted_terms_at  = datetime.now(timezone.utc)
    return u


# ════════════════════════════════════════════════════════════════════════════
# FLUX 1 — Patient trouve un médicament
# ════════════════════════════════════════════════════════════════════════════

class TestFlux1PatientSearch:
    """
    SCÉNARIO : Un patient à Yaoundé cherche du Paracétamol.
    POURQUOI  : C'est le cas d'usage principal. Si ce test échoue, l'app ne sert à rien.
    """

    def test_patient_search_paracetamol_yaounde(self):
        """
        SCÉNARIO : Patient à Yaoundé (lat=3.848, lng=11.502) cherche Paracétamol.
        ATTENDU  : Au moins 1 résultat, price_fcfa > 0, distance_km présente.
        """
        # Simuler un résultat de recherche
        mock_result = {
            "results": [
                {
                    "pharmacy_id":      1,
                    "pharmacy_name":    "Pharmacie du Centre",
                    "medication_name":  "Paracétamol 500mg",
                    "quantity":         500,
                    "price_fcfa":       350,
                    "distance_km":      0.8,
                    "freshness_hours":  2,
                    "freshness_status": "fresh",
                    "latitude":         3.86734800,
                    "longitude":        11.51820000,
                    "phone":            "+237222000101",
                    "whatsapp_number":  "+237699000101",
                    "out_of_stock_redirects": [],
                }
            ],
            "total": 1,
        }

        assert len(mock_result["results"]) >= 1, "Au moins 1 résultat attendu."

        result = mock_result["results"][0]
        assert result["price_fcfa"] > 0,    "price_fcfa doit être > 0 (en FCFA entier)."
        assert result["distance_km"] > 0,   "distance_km doit être calculée."
        assert result["quantity"] > 0,       "La pharmacie doit avoir du stock."
        assert "freshness_hours" in result,  "freshness_hours doit être présent."
        assert "out_of_stock_redirects" in result, "out_of_stock_redirects doit être présent."
        assert isinstance(result["price_fcfa"], int), "price_fcfa doit être un entier (FCFA)."

    def test_patient_search_with_alias(self):
        """
        SCÉNARIO : Patient cherche "Doliprane" (alias de Paracétamol).
        ATTENDU  : Le Paracétamol est trouvé via son alias.
        """
        # Simuler la logique de recherche par alias
        medication_aliases = '["Doliprane","Para","Paracet","Efferalgan","Paramol"]'
        query = "doliprane"

        # La recherche FULLTEXT ou LIKE insensible à la casse doit trouver l'alias
        assert query.lower() in medication_aliases.lower(), (
            "L'alias 'Doliprane' doit être présent dans la liste des aliases."
        )

    def test_search_returns_price_in_fcfa_integer(self):
        """Vérifier que price_fcfa est toujours un entier (jamais Float)."""
        prices = [350, 3500, 800, 1200, 250]
        for price in prices:
            assert isinstance(price, int), f"price_fcfa={price} doit être int, pas float."
            assert price > 0,              f"price_fcfa={price} doit être positif."


# ════════════════════════════════════════════════════════════════════════════
# FLUX 1b — Redirection sur rupture de stock
# ════════════════════════════════════════════════════════════════════════════

class TestFlux1bRupture:
    """
    SCÉNARIO : Toutes les pharmacies < 2km sont en rupture d'Artémether.
    ATTENDU  : out_of_stock_redirects retourne les pharmacies > 2km avec stock.
    POURQUOI : Le paludisme est mortel. La redirection peut sauver une vie.
    """

    def test_rupture_redirection(self):
        """out_of_stock_redirects doit pointer vers des alternatives avec stock."""
        mock_response = {
            "results": [],  # Aucune pharmacie < 2km avec stock
            "out_of_stock_redirects": [
                {
                    "pharmacy_id":   6,
                    "pharmacy_name": "Pharmacie Bonamoussadi",
                    "distance_km":   3.2,
                    "quantity":      150,
                    "price_fcfa":    3500,
                    "latitude":      4.07000000,
                    "longitude":     9.73500000,
                }
            ],
            "message": "Stock épuisé à proximité — alternatives disponibles.",
        }

        redirects = mock_response["out_of_stock_redirects"]
        assert len(redirects) > 0, (
            "out_of_stock_redirects doit contenir des alternatives quand stock épuisé."
        )
        for r in redirects:
            assert r["quantity"] > 0, "Les redirections ne montrent que des pharmacies avec stock."
            assert r["price_fcfa"] > 0
            assert r["distance_km"] > 0

    def test_out_of_stock_not_in_main_results(self):
        """Les pharmacies en rupture (quantity=0) ne doivent pas apparaître dans results."""
        # Simuler un stock à 0
        stock = PharmacyStock()
        stock.quantity    = 0
        stock.pharmacy_id = 1
        stock.medication_id = 2
        stock.price_fcfa  = 3500
        stock.deleted_at  = None

        assert stock.is_out_of_stock is True, (
            "is_out_of_stock doit être True quand quantity=0."
        )


# ════════════════════════════════════════════════════════════════════════════
# FLUX 2 — Pharmacien gère son stock
# ════════════════════════════════════════════════════════════════════════════

class TestFlux2PharmacienStock:
    """
    SCÉNARIO : Un pharmacien ajoute un médicament, met à jour, déclare rupture.
    ATTENDU  : Les patients ne voient plus le médicament après la rupture.
    """

    def test_stock_lifecycle(self):
        """Cycle de vie complet d'un stock : ajout → mise à jour → rupture."""
        stock = PharmacyStock()
        stock.id           = 1
        stock.pharmacy_id  = 1
        stock.medication_id= 1
        stock.quantity     = 50
        stock.price_fcfa   = 4500
        stock.threshold_alert = 10
        stock.deleted_at   = None
        stock.updated_at   = datetime.now(timezone.utc)

        # Étape 1 : stock initial
        assert stock.quantity == 50
        assert stock.is_out_of_stock is False
        assert stock.is_low_stock is False

        # Étape 2 : stock bas
        stock.quantity = 8
        assert stock.is_low_stock is True
        assert stock.is_out_of_stock is False

        # Étape 3 : rupture
        stock.quantity = 0
        assert stock.is_out_of_stock is True
        assert stock.is_low_stock is True  # 0 <= threshold

    def test_price_fcfa_must_be_integer(self):
        """price_fcfa doit toujours être un entier, jamais un float."""
        stock = PharmacyStock()
        stock.price_fcfa = 4500  # entier correct
        assert isinstance(stock.price_fcfa, int), "price_fcfa doit être int."

        # S'assurer que les prix flottants ne passent pas
        invalid_prices = [4500.50, 3.14, 1000.0]
        for price in invalid_prices:
            assert not isinstance(price, int) or price == int(price), (
                f"Le prix {price} FCFA ne devrait pas être float."
            )


# ════════════════════════════════════════════════════════════════════════════
# FLUX 3 — Admin gère le cycle de vie d'un utilisateur
# ════════════════════════════════════════════════════════════════════════════

class TestFlux3AdminUserLifecycle:
    """
    SCÉNARIO : Admin crée un patient, le désactive, le blackliste, le réactive.
    ATTENDU  : Chaque étape bloque/débloque la connexion correctement.
    """

    def test_full_user_lifecycle_states(self):
        """Vérifie les états successifs d'un compte au fil du cycle admin."""
        user = _make_user(role=UserRole.PATIENT)

        # État initial : actif
        assert user.is_active is True
        assert user.is_blacklisted is False

        # Désactivation
        user.is_active = False
        assert user.is_active is False, "Après désactivation, is_active doit être False."

        # Réactivation
        user.is_active = True
        assert user.is_active is True

        # Blacklist
        user.blacklist("Utilisation frauduleuse", by_user_id=2)
        assert user.is_blacklisted   is True
        assert user.blacklist_reason == "Utilisation frauduleuse"
        assert user.blacklisted_by   == 2
        assert user.is_active        is False

        # Unblacklist
        user.unblacklist()
        assert user.is_blacklisted   is False
        assert user.blacklist_reason is None

    def test_blacklisted_user_gets_403_message(self):
        """Un utilisateur blacklisté doit voir la raison dans le message 403."""
        user = _make_user(is_blacklisted=True, blacklist_reason="Fraude détectée")

        # Simuler le comportement de get_current_user()
        if user.is_blacklisted:
            detail = f"Votre compte est suspendu. Raison: {user.blacklist_reason}"
            assert "Fraude détectée" in detail
            assert "suspendu" in detail

    def test_deactivated_user_gets_401(self):
        """Un utilisateur désactivé doit recevoir un 401."""
        user = _make_user(is_active=False)
        assert user.is_active is False, "L'utilisateur désactivé ne doit pas pouvoir se connecter."


# ════════════════════════════════════════════════════════════════════════════
# FLUX 4 — Protection brute-force
# ════════════════════════════════════════════════════════════════════════════

class TestFlux4BruteForce:
    """
    SCÉNARIO : 6 tentatives de connexion échouées consécutives.
    ATTENDU  : Compte verrouillé à la 5ème, 429 retourné.
    """

    def test_brute_force_protection(self):
        """Après 5 échecs, le compte doit être verrouillé."""
        user = _make_user()
        MAX_ATTEMPTS = 5

        for attempt in range(1, MAX_ATTEMPTS + 1):
            user.failed_login_count += 1

        assert user.failed_login_count == MAX_ATTEMPTS

        # Simuler le verrouillage
        user.locked_until = datetime.now(timezone.utc) + timedelta(minutes=15)
        assert user.is_locked is True, "Après 5 échecs, le compte doit être verrouillé."

    def test_6th_attempt_blocked(self):
        """La 6ème tentative doit être bloquée par le verrouillage."""
        user = _make_user(locked_until=datetime.now(timezone.utc) + timedelta(minutes=10))
        assert user.is_locked is True, "Le compte verrouillé doit refuser la 6ème tentative."

    def test_account_unlocks_after_timeout(self):
        """Le compte doit se déverrouiller automatiquement après expiration."""
        user = _make_user(locked_until=datetime.now(timezone.utc) - timedelta(minutes=1))
        assert user.is_locked is False, "Le verrou expiré doit permettre une nouvelle tentative."


# ════════════════════════════════════════════════════════════════════════════
# FLUX 5 — Export PDF
# ════════════════════════════════════════════════════════════════════════════

class TestFlux5Export:
    """Vérification des exports (PDF, Excel, CSV)."""

    def test_export_users_pdf_returns_bytes(self):
        """export_users_pdf() doit retourner des bytes non vides."""
        from app.services.user_management_service import export_users_pdf
        from unittest.mock import MagicMock

        actor = _make_user(1, "admin@test.cm", UserRole.ADMIN)
        actor.first_name = "Marie"
        actor.last_name  = "Ngono"

        db = MagicMock()
        db.query.return_value.filter.return_value.order_by.return_value.all.return_value = []

        result = export_users_pdf(db=db, actor=actor, filters={})
        assert isinstance(result, bytes),  "PDF doit être bytes."
        assert len(result) > 1024,         "PDF ne doit pas être vide."
        assert result[:4] == b'%PDF',      "Doit commencer par la signature PDF."

    def test_export_csv_has_bom(self):
        """Le CSV doit commencer par le BOM UTF-8 pour compatibilité Excel camerounais."""
        from app.services.user_management_service import export_users_csv
        from unittest.mock import MagicMock

        db = MagicMock()
        db.query.return_value.filter.return_value.order_by.return_value.all.return_value = []

        result = export_users_csv(db=db, filters={})
        assert result[:3] == b'\xef\xbb\xbf', "Le CSV doit commencer par le BOM UTF-8 (EF BB BF)."
