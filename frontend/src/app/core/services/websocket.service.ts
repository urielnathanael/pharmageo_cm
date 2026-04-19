// ============================================================
// PharmaGeo CM — Service WebSocket Angular
// Fichier    : src/app/core/services/websocket.service.ts
// Auteur     : Nathanael Ketsiam
// Version    : 1.0 | Avril 2026
// Description: Connexion WebSocket avec reconnexion automatique
//              (backoff exponentiel). Pas de connexion si hors ligne.
// ============================================================
import { Injectable, OnDestroy } from '@angular/core';
import { Observable, Subject, Subscription, timer } from 'rxjs';
import { environment } from '../../../environments/environment';
import { AuthService } from './auth.service';
import { ToastService } from './toast.service';
import { OfflineService } from './offline.service';

export interface WsMessage {
  type:                 string;
  pharmacy_id?:         number;
  pharmacy_name?:       string;
  medication_id?:       number;
  medication_name?:     string;
  new_quantity?:        number;
  message?:             string;
  redirect_pharmacies?: any[];
  timestamp?:           string;
  alert_type?:          string;
}

@Injectable({ providedIn: 'root' })
export class WebsocketService implements OnDestroy {

  private _ws:            WebSocket | null = null;
  private _message$       = new Subject<WsMessage>();
  private _reconnectAttempt = 0;
  private _maxReconnectAttempt = 5;
  private _reconnectDelays    = [1000, 2000, 4000, 8000, 16000]; // backoff exponentiel
  private _reconnectTimer: Subscription | null = null;
  private _connected     = false;
  private _userId:       number | null = null;
  private _offlineSub:   Subscription | null = null;
  private _destroyed     = false;

  constructor(
    private auth:    AuthService,
    private toast:   ToastService,
    private offline: OfflineService,
  ) {}

  // ── Connexion ─────────────────────────────────────────────────────────

  connect(userId: number): void {
    this._userId = userId;

    // Ne pas connecter si hors ligne
    this._offlineSub = this.offline.isOnline$.subscribe(online => {
      if (online && !this._connected && !this._destroyed) {
        this._doConnect();
      }
    });
  }

  private _doConnect(): void {
    if (this._ws || this._destroyed) return;

    const token = this.auth.getToken();
    if (!token || !this._userId) return;

    const url = `${environment.wsUrl}/${this._userId}?token=${token}`;

    try {
      this._ws = new WebSocket(url);

      this._ws.onopen = () => {
        this._connected       = true;
        this._reconnectAttempt = 0;
        console.log('[WS] Connecté.');
      };

      this._ws.onmessage = (event) => {
        try {
          const msg: WsMessage = JSON.parse(event.data);
          this._message$.next(msg);
          this._handleMessage(msg);
        } catch {
          console.warn('[WS] Message non parsable:', event.data);
        }
      };

      this._ws.onclose = (event) => {
        this._connected = false;
        this._ws        = null;
        console.log(`[WS] Déconnecté (code=${event.code}).`);

        // Ne pas reconnecter si fermeture volontaire ou token invalide
        if (event.code === 1000 || event.code === 1008 || this._destroyed) return;

        this._scheduleReconnect();
      };

      this._ws.onerror = (err) => {
        console.error('[WS] Erreur:', err);
      };

    } catch (e) {
      console.error('[WS] Impossible d\'ouvrir WebSocket:', e);
      this._scheduleReconnect();
    }
  }

  // ── Reconnexion avec backoff exponentiel ──────────────────────────────

  private _scheduleReconnect(): void {
    if (this._reconnectAttempt >= this._maxReconnectAttempt || this._destroyed) {
      console.warn('[WS] Nombre maximum de tentatives atteint. Abandon.');
      return;
    }

    const delay = this._reconnectDelays[
      Math.min(this._reconnectAttempt, this._reconnectDelays.length - 1)
    ];
    this._reconnectAttempt++;

    console.log(`[WS] Reconnexion dans ${delay}ms (tentative ${this._reconnectAttempt})...`);
    this._reconnectTimer = timer(delay).subscribe(() => {
      if (!this._destroyed) this._doConnect();
    });
  }

  // ── Gestion des messages reçus ────────────────────────────────────────

  private _handleMessage(msg: WsMessage): void {
    switch (msg.type) {
      case 'stock_out':
        this.toast.show(
          `⚠️ Rupture — ${msg.pharmacy_name} : ${msg.medication_name}`,
          'warning'
        );
        break;

      case 'restock':
        this.toast.show(
          `✅ Réappro — ${msg.pharmacy_name} : ${msg.medication_name} dispo`,
          'success'
        );
        break;

      case 'alert':
        this.toast.show(msg.message || 'Alerte PharmaGeo', 'info');
        break;
    }
  }

  // ── Observable messages ───────────────────────────────────────────────

  onMessage(): Observable<WsMessage> {
    return this._message$.asObservable();
  }

  // ── Déconnexion ───────────────────────────────────────────────────────

  disconnect(): void {
    this._destroyed = false; // reset pour permettre reconnexion future
    this._reconnectTimer?.unsubscribe();
    if (this._ws) {
      this._ws.close(1000, 'Déconnexion volontaire.');
      this._ws = null;
    }
    this._connected = false;
  }

  // ── Envoi d'un ping ───────────────────────────────────────────────────

  ping(): void {
    if (this._ws?.readyState === WebSocket.OPEN) {
      this._ws.send(JSON.stringify({ type: 'ping' }));
    }
  }

  get isConnected(): boolean { return this._connected; }

  ngOnDestroy(): void {
    this._destroyed = true;
    this._offlineSub?.unsubscribe();
    this._reconnectTimer?.unsubscribe();
    this.disconnect();
    this._message$.complete();
  }
}
