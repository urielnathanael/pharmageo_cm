# ============================================================
# PharmaGeo CM — Service anti-double inscription
# Fichier    : backend/app/services/unique_identity_service.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Description: Détection de doublons cross-rôles basée sur téléphone,
#              email et numéro de pièce d'identité hashé.
#              Conformité : pharmafind_structure.md PARTIE 1 § 1.3
# RÈGLE 7 skills : Un numéro de téléphone = UN seul compte dans tout le système
# ============================================================

from __future__ import annotations

import hashlib
from datetime import datetime, timezone

from loguru import logger
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.models import User, UserIdentity, SecurityAlert


def _hash_piece(numero: str) -> str:
    """
    Hash SHA-256 du numéro de pièce d'identité + sel IDENTITY_SALT.
    Non réversible — ne stocke jamais le numéro en clair.
    """
    sel = getattr(settings, 'IDENTITY_SALT', settings.JWT_SECRET_KEY[:32])
    return hashlib.sha256((numero + sel).encode()).hexdigest()


def telephone_deja_utilise(db: Session, telephone: str) -> bool:
    """
    Vérifie qu'un numéro de téléphone n'est pas déjà enregistré
    dans le système, TOUS rôles confondus (RÈGLE 7 skill).
    Inclut les comptes soft-deleted.
    """
    return db.query(User).filter(
        User.phone == telephone
    ).first() is not None


def piece_identite_deja_utilisee(db: Session, numero_piece: str) -> bool:
    """
    Vérifie qu'un numéro de pièce d'identité (via son hash)
    n'est pas déjà associé à un autre compte.
    """
    h = _hash_piece(numero_piece)
    return db.query(UserIdentity).filter(
        UserIdentity.piece_hash == h
    ).first() is not None


def get_piece_hash(numero_piece: str) -> str:
    """Retourne le hash d'un numéro de pièce pour stockage."""
    return _hash_piece(numero_piece)


def detecter_double_inscription(
    db:          Session,
    telephone:   str,
    email:       str,
    role_tente:  str,
    ip_address:  str | None = None,
) -> list[dict]:
    """
    Détecte une tentative de double inscription cross-rôle.
    Crée une SecurityAlert si un conflit est détecté.
    Retourne une liste de conflits (vide = pas de problème).
    """
    conflits = []

    existant = db.query(User).filter(
        (User.phone == telephone) | (User.email == email)
    ).first()

    if existant and existant.role.value != role_tente:
        conflit = {
            "type": "cross_role",
            "message": (
                f"Téléphone ou email déjà enregistré avec le rôle "
                f"{existant.role.value}. Impossible de créer un second compte."
            ),
            "existing_role": existant.role.value,
        }
        conflits.append(conflit)

        # Créer une alerte de sécurité (visible par admin)
        alerte = SecurityAlert(
            type_alerte  = "double_inscription_tentative",
            description  = (
                f"Tentative d'inscription en tant que '{role_tente}' "
                f"avec des données déjà utilisées (rôle existant : {existant.role.value})"
            ),
            ip_address       = ip_address,
            user_id          = existant.id,
            donnees_contexte = {
                "telephone":   telephone,
                "email":       email,
                "role_tente":  role_tente,
                "role_existant": existant.role.value,
                "timestamp":   datetime.now(timezone.utc).isoformat(),
            },
        )
        db.add(alerte)
        db.flush()

        logger.warning(
            f"[SÉCURITÉ] Double inscription détectée — "
            f"telephone={telephone} email={email} "
            f"role_tente={role_tente} role_existant={existant.role.value} "
            f"ip={ip_address}"
        )

    return conflits


def creer_identite(
    db:             Session,
    user_id:        int,
    type_piece:     str,
    numero_piece:   str,
    nom_piece:      str,
    prenom_piece:   str,
    date_naissance: datetime,
) -> UserIdentity:
    """
    Crée une entrée d'identité KYC pour un utilisateur.
    Le numéro de pièce est haché immédiatement — jamais stocké en clair.
    Lève ValueError si la pièce est déjà utilisée.
    """
    if piece_identite_deja_utilisee(db, numero_piece):
        raise ValueError(
            "Ce numéro de pièce d'identité est déjà associé à un compte existant."
        )

    from app.models.models import IdentityType
    try:
        type_enum = IdentityType(type_piece)
    except ValueError:
        raise ValueError(f"Type de pièce invalide : {type_piece}")

    identite = UserIdentity(
        user_id        = user_id,
        type_piece     = type_enum,
        piece_hash     = _hash_piece(numero_piece),
        nom_piece      = nom_piece,
        prenom_piece   = prenom_piece,
        date_naissance = date_naissance,
    )
    db.add(identite)
    db.flush()

    logger.info(
        f"[KYC] Identité créée pour user_id={user_id} "
        f"type_piece={type_piece}"
    )
    return identite
