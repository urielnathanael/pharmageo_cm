// ============================================================
// PharmaGeo CM — Service natif Capacitor
// Fichier    : src/app/core/services/native.service.ts
// Auteur     : Nathanael Ketsiam
// Version    : 1.0 | Avril 2026
// Description: Encapsule les plugins Capacitor pour Angular.
//              Détecte automatiquement web vs mobile natif.
// ============================================================
import { Injectable } from '@angular/core';
import { Observable, from, fromEvent, merge, of } from 'rxjs';
import { map, startWith } from 'rxjs/operators';

export interface GeoPosition {
  latitude:  number;
  longitude: number;
  accuracy?: number;
}

export interface NetworkStatus {
  connected:       boolean;
  connectionType?: string;
}

@Injectable({ providedIn: 'root' })
export class NativeService {

  // ── Détection plateforme ──────────────────────────────────────────────

  isNative(): boolean {
    return typeof (window as any)?.Capacitor?.isNativePlatform === 'function'
      && (window as any).Capacitor.isNativePlatform();
  }

  // ── Géolocalisation ───────────────────────────────────────────────────

  /**
   * Retourne la position courante.
   * Sur mobile natif : utilise @capacitor/geolocation (plus précis, permissions gérées).
   * Sur web : utilise navigator.geolocation standard.
   */
  async getCurrentPosition(): Promise<GeoPosition> {
    if (this.isNative()) {
      try {
        const { Geolocation } = await import('@capacitor/geolocation');
        await Geolocation.requestPermissions();
        const pos = await Geolocation.getCurrentPosition({
          enableHighAccuracy: true,
          timeout:            10000,
        });
        return {
          latitude:  pos.coords.latitude,
          longitude: pos.coords.longitude,
          accuracy:  pos.coords.accuracy,
        };
      } catch {
        return this._webGeoPosition();
      }
    }
    return this._webGeoPosition();
  }

  private _webGeoPosition(): Promise<GeoPosition> {
    return new Promise((resolve, reject) => {
      if (!navigator.geolocation) {
        reject(new Error('Géolocalisation non supportée par ce navigateur.'));
        return;
      }
      navigator.geolocation.getCurrentPosition(
        pos => resolve({
          latitude:  pos.coords.latitude,
          longitude: pos.coords.longitude,
          accuracy:  pos.coords.accuracy,
        }),
        err => reject(err),
        { enableHighAccuracy: true, timeout: 10000, maximumAge: 30000 },
      );
    });
  }

  // ── Notifications locales ─────────────────────────────────────────────

  /**
   * Planifie une notification locale.
   * @param title     Titre de la notification
   * @param body      Corps du message
   * @param scheduleAt Date/heure d'envoi (undefined = immédiat)
   */
  async scheduleLocalNotification(
    title:       string,
    body:        string,
    scheduleAt?: Date,
  ): Promise<void> {
    if (!this.isNative()) {
      console.log(`[LOCAL NOTIF] ${title}: ${body}`);
      return;
    }
    try {
      const { LocalNotifications } = await import('@capacitor/local-notifications');
      await LocalNotifications.requestPermissions();
      await LocalNotifications.schedule({
        notifications: [{
          id:       Date.now(),
          title,
          body,
          ...(scheduleAt ? { schedule: { at: scheduleAt } } : {}),
          channelId: 'pharmageo-alerts',
        }],
      });
    } catch (e) {
      console.error('Erreur notification locale:', e);
    }
  }

  // ── État réseau ───────────────────────────────────────────────────────

  /**
   * Observable du statut réseau — émet à chaque changement de connectivité.
   */
  getNetworkStatus(): Observable<NetworkStatus> {
    if (this.isNative()) {
      // Sur natif : utilise @capacitor/network
      return new Observable(observer => {
        let handler: any;
        import('@capacitor/network').then(({ Network }) => {
          Network.getStatus().then(s => observer.next({
            connected:      s.connected,
            connectionType: s.connectionType,
          }));
          Network.addListener('networkStatusChange', s => {
            observer.next({ connected: s.connected, connectionType: s.connectionType });
          }).then(h => { handler = h; });
        });
        return () => { handler?.remove(); };
      });
    }

    // Sur web : navigator.onLine + events
    return merge(
      of(navigator.onLine),
      fromEvent(window, 'online').pipe(map(() => true)),
      fromEvent(window, 'offline').pipe(map(() => false)),
    ).pipe(
      startWith(navigator.onLine),
      map(connected => ({ connected: connected as boolean })),
    );
  }

  // ── WhatsApp ──────────────────────────────────────────────────────────

  /**
   * Ouvre WhatsApp avec un numéro et un message pré-rempli.
   * @param phone   Numéro format international (+237XXXXXXXXX)
   * @param message Message pré-rempli
   */
  openWhatsApp(phone: string, message: string): void {
    const clean = phone.replace(/\D/g, '');
    const url   = `https://wa.me/${clean}?text=${encodeURIComponent(message)}`;
    if (this.isNative()) {
      (window as any).open(url, '_system');
    } else {
      window.open(url, '_blank');
    }
  }
}
