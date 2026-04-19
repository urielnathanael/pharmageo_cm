# ============================================================
# PharmaGeo CM — Router WebSocket
# Fichier    : backend/app/routers/ws.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Description: Endpoint WebSocket avec authentification JWT.
#              Fermeture immédiate si token invalide (1008).
# ============================================================


from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status
from jose import JWTError
from loguru import logger
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import SessionLocal
from app.models.models import User
from app.services.ws_manager import manager
from app.utils.rate_limiter import decode_token
from typing import Optional

router = APIRouter(tags=["WebSocket"])


def _get_user_from_token(token: str, db: Session) -> Optional[User]:
    """
    Valide le JWT et retourne l'utilisateur.
    Retourne None si le token est invalide ou l'utilisateur introuvable.
    """
    try:
        payload  = decode_token(token)
        user_id  = payload.get("sub")
        if user_id is None:
            return None
    except JWTError:
        return None

    user = db.query(User).filter(
        User.id         == int(user_id),
        User.is_active  == True,       # noqa: E712
        User.deleted_at == None,       # noqa: E711
    ).first()

    if not user or user.is_blacklisted:
        return None

    return user


@router.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: int) -> None:
    """
    Endpoint WebSocket principal.

    Authentification : token JWT dans le query param ?token=... ou header Authorization.
    Fermeture 1008 Policy Violation si token invalide.

    Messages entrants supportés :
      { "type": "ping" }                → réponse { "type": "pong" }
      { "type": "subscribe_pharmacy", "pharmacy_id": N }

    Messages sortants :
      stock_out, restock, stock_update, alert
    """
    # ── Extraction du token ───────────────────────────────────────────────
    token = websocket.query_params.get("token") or \
            websocket.headers.get("authorization", "").replace("Bearer ", "")

    if not token:
        await websocket.close(code=1008, reason="Token manquant.")
        return

    # ── Validation du token ───────────────────────────────────────────────
    db   = SessionLocal()
    user = None
    try:
        user = _get_user_from_token(token, db)
    finally:
        db.close()

    if not user:
        await websocket.close(code=1008, reason="Token invalide ou utilisateur inactif.")
        logger.warning(f"[WS] Connexion refusée pour user_id={user_id} — token invalide.")
        return

    # Vérifier cohérence user_id / token
    if user.id != user_id:
        await websocket.close(code=1008, reason="user_id ne correspond pas au token.")
        return

    # ── Connexion acceptée ────────────────────────────────────────────────
    await manager.connect(websocket, user.id, user.role.value)

    try:
        # Envoyer un message de bienvenue
        await manager.broadcast_to_user(user.id, {
            "type":    "connected",
            "message": f"Connecté en tant que {user.email}",
            "user_id": user.id,
            "role":    user.role.value,
        })

        # Boucle de réception des messages entrants
        while True:
            try:
                data = await websocket.receive_json()
                msg_type = data.get("type", "")

                if msg_type == "ping":
                    await websocket.send_json({"type": "pong"})

                elif msg_type == "subscribe_pharmacy":
                    pharmacy_id = data.get("pharmacy_id")
                    logger.debug(f"[WS] user={user.id} souscrit pharmacy={pharmacy_id}")
                    await websocket.send_json({
                        "type":       "subscribed",
                        "pharmacy_id": pharmacy_id,
                    })

            except WebSocketDisconnect:
                break

    except WebSocketDisconnect:
        pass
    except Exception as e:
        logger.error(f"[WS] Erreur inattendue user={user.id}: {e}")
    finally:
        manager.disconnect(websocket, user.id)
