# ============================================================
# PharmaGeo CM — WebSocket Connection Manager
# Fichier    : backend/app/services/ws_manager.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Description: Gestion des connexions WebSocket actives.
#              Broadcast ciblé par user, par rôle, par stock.
# ============================================================

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import DefaultDict
from collections import defaultdict

from fastapi import WebSocket
from loguru import logger


class ConnectionManager:
    """
    Gestionnaire centralisé des connexions WebSocket.

    Maintient un registre des connexions actives indexé par user_id.
    Un même utilisateur peut avoir plusieurs sessions simultanées (multi-onglets).
    """

    def __init__(self) -> None:
        # { user_id: [WebSocket, ...] }
        self._connections: DefaultDict[int, list[WebSocket]] = defaultdict(list)
        # { user_id: role }  — pour le broadcast par rôle
        self._user_roles: dict[int, str] = {}

    # ── Connexion / Déconnexion ───────────────────────────────────────────

    async def connect(self, websocket: WebSocket, user_id: int, role: str = "patient") -> None:
        """Accepte et enregistre une connexion WebSocket."""
        await websocket.accept()
        self._connections[user_id].append(websocket)
        self._user_roles[user_id] = role
        total = sum(len(v) for v in self._connections.values())
        logger.info(
            f"[WS] Connexion : user_id={user_id} role={role} "
            f"— {total} connexion(s) active(s)"
        )

    def disconnect(self, websocket: WebSocket, user_id: int) -> None:
        """Retire une connexion WebSocket du registre."""
        sockets = self._connections.get(user_id, [])
        if websocket in sockets:
            sockets.remove(websocket)
        if not sockets:
            self._connections.pop(user_id, None)
            self._user_roles.pop(user_id, None)

        total = sum(len(v) for v in self._connections.values())
        logger.info(
            f"[WS] Déconnexion : user_id={user_id} "
            f"— {total} connexion(s) restante(s)"
        )

    # ── Envoi ciblé ───────────────────────────────────────────────────────

    async def broadcast_to_user(self, user_id: int, message: dict) -> None:
        """Envoie un message JSON à toutes les sessions d'un utilisateur."""
        sockets = self._connections.get(user_id, [])
        dead: list[WebSocket] = []
        for ws in sockets:
            try:
                await ws.send_text(json.dumps(message, ensure_ascii=False))
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws, user_id)

    async def broadcast_to_role(self, role: str, message: dict) -> None:
        """Envoie un message à tous les utilisateurs connectés d'un rôle donné."""
        target_users = [uid for uid, r in self._user_roles.items() if r == role]
        for user_id in target_users:
            await self.broadcast_to_user(user_id, message)
        if target_users:
            logger.debug(f"[WS] Broadcast rôle={role} → {len(target_users)} user(s)")

    async def broadcast_stock_update(
        self,
        pharmacy_id:     int,
        pharmacy_name:   str,
        medication_id:   int,
        medication_name: str,
        new_quantity:    int,
        redirect_pharmacies: list[dict] | None = None,
    ) -> None:
        """
        Notifie tous les patients connectés d'une mise à jour de stock.

        Si new_quantity == 0  → alerte de rupture (type='stock_out')
        Si new_quantity > 0 après rupture → alerte de restockage (type='restock')
        """
        msg_type = "stock_out" if new_quantity == 0 else (
            "restock" if new_quantity > 0 else "stock_update"
        )

        if msg_type == "stock_out":
            text = f"Rupture de stock — {pharmacy_name} — {medication_name}"
        elif msg_type == "restock":
            text = f"Réapprovisionnement — {pharmacy_name} — {medication_name} ({new_quantity} unités)"
        else:
            text = f"Mise à jour stock — {pharmacy_name} — {medication_name}"

        message = {
            "type":              msg_type,
            "pharmacy_id":       pharmacy_id,
            "pharmacy_name":     pharmacy_name,
            "medication_id":     medication_id,
            "medication_name":   medication_name,
            "new_quantity":      new_quantity,
            "message":           text,
            "redirect_pharmacies": redirect_pharmacies or [],
            "timestamp":         datetime.now(timezone.utc).isoformat(),
        }

        # Notifier tous les patients connectés
        await self.broadcast_to_role("patient", message)
        logger.info(f"[WS] {msg_type.upper()} diffusé : {text}")

    async def send_alert(self, user_id: int, alert_type: str, message: str) -> None:
        """Envoie une alerte générique à un utilisateur spécifique."""
        await self.broadcast_to_user(user_id, {
            "type":      "alert",
            "alert_type": alert_type,
            "message":   message,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

    # ── Statistiques ──────────────────────────────────────────────────────

    @property
    def active_connections_count(self) -> int:
        return sum(len(v) for v in self._connections.values())

    @property
    def connected_users(self) -> list[int]:
        return list(self._connections.keys())


# Singleton partagé dans toute l'application
manager = ConnectionManager()
