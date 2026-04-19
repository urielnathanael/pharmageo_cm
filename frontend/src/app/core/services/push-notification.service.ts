// ============================================================
// PharmaGeo CM — Service notifications push
// Fichier    : src/app/core/services/push-notification.service.ts
// Auteur     : Nathanael Ketsiam
// Version    : 1.0 | Avril 2026
// Description: Gestion des push notifications Capacitor.
//              Alertes de rupture de stock en temps réel.
// ============================================================
import { Injectable } from '@angular/core';
import { Router } from '@angular/router';
import { Observable, Subject } from 'rxjs';
import { ApiService } from './api.service';
import { ToastService } from './toast.service';
import { NativeService } from './native.service';

export interface PushNotificationPayload {
  title: string;
  body:  string;
  data?: Record<string, string>;
}

@Injectable({ providedIn: 'root' })
export class PushNotificationService {

  private _notification$ = new Subject<PushNotificationPayload>();

  constructor(
    private api:    ApiService,
    private toast:  ToastService,
    private native: NativeService,
    private router: Router,
  ) {}

  // ── Initialisation (appeler dans AppComponent.ngOnInit) ───────────────

  async initialize(): Promise<void> {
    if (!this.native.isNative()) return;

    try {
      const { PushNotifications } = await import('@capacitor/push-notifications');

      // 1. Demander les permissions
      const perm = await PushNotifications.requestPermissions();
      if (perm.receive !== 'granted') {
        console.warn('[PUSH] Permission refusée par l\'utilisateur.');
        return;
      }

      // 2. S'enregistrer auprès de Firebase
      await PushNotifications.register();

      // 3. Récupérer le token et l'envoyer au backend
      PushNotifications.addListener('registration', token => {
        this.registerToken(token.value);
      });

      PushNotifications.addListener('registrationError', err => {
        console.error('[PUSH] Erreur d\'enregistrement:', err);
      });

      // 4. Notification reçue en foreground
      PushNotifications.addListener('pushNotificationReceived', notification => {
        const payload: PushNotificationPayload = {
          title: notification.title || 'PharmaGeo CM',
          body:  notification.body  || '',
          data:  notification.data,
        };
        this._notification$.next(payload);
        this.toast.show(payload.body, 'info');
        this._handleNavigation(payload.data);
      });

      // 5. Notification tapée (app en background)
      PushNotifications.addListener('pushNotificationActionPerformed', action => {
        this._handleNavigation(action.notification.data);
      });

    } catch (e) {
      console.error('[PUSH] Initialisation échouée:', e);
    }
  }

  // ── Envoyer le token au backend ───────────────────────────────────────

  registerToken(token: string): void {
    this.api.put('/profile/push-token', { device_push_token: token }).subscribe({
      next: () => console.log('[PUSH] Token enregistré.'),
      error: e  => console.error('[PUSH] Échec enregistrement token:', e),
    });
  }

  // ── Observable des notifications reçues ──────────────────────────────

  onNotificationReceived(): Observable<PushNotificationPayload> {
    return this._notification$.asObservable();
  }

  // ── Navigation après tap ──────────────────────────────────────────────

  private _handleNavigation(data?: Record<string, string>): void {
    if (!data) return;
    if (data['type'] === 'stock_out' || data['type'] === 'restock') {
      this.router.navigate(['/search']);
    } else if (data['pharmacy_id']) {
      this.router.navigate(['/pharmacy', data['pharmacy_id']]);
    }
  }
}
