// Nathanael Ketsiam — PharmaGeo CM — offline.service.ts
import { Injectable } from '@angular/core';
import { BehaviorSubject, Observable, fromEvent, merge } from 'rxjs';
import { map } from 'rxjs/operators';

@Injectable({ providedIn: 'root' })
export class OfflineService {
  private offlineSubject = new BehaviorSubject<boolean>(!navigator.onLine);

  isOffline(): Observable<boolean> {
    return merge(
      this.offlineSubject.asObservable(),
      fromEvent(window, 'online').pipe(map(() => false)),
      fromEvent(window, 'offline').pipe(map(() => true))
    );
  }

  saveSearchResult(query: string, results: unknown): void {
    try {
      const cache = this.loadCache();
      const idx = cache.findIndex((c: { query: string }) => c.query === query);
      if (idx > -1) cache.splice(idx, 1);
      cache.unshift({ query, results, savedAt: new Date().toISOString() });
      while (cache.length > 10) cache.pop();
      localStorage.setItem('pharmageo_offline_searches', JSON.stringify(cache));
    } catch { /* storage full */ }
  }

  getOfflineResults(query: string): unknown | null {
    try {
      const cache = this.loadCache();
      return cache.find((c: { query: string }) => c.query === query)?.results ?? null;
    } catch { return null; }
  }

  getCachedPharmacies(): unknown[] {
    try {
      return JSON.parse(localStorage.getItem('pharmageo_cached_pharmacies') ?? '[]');
    } catch { return []; }
  }

  private loadCache(): any[] {
    try {
      return JSON.parse(localStorage.getItem('pharmageo_offline_searches') ?? '[]');
    } catch { return []; }
  }
}
