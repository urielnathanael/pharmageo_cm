// Nathanael Ketsiam — PharmaGeo CM — search.service.ts (L99)
import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable, of } from 'rxjs';
import { map, tap, catchError } from 'rxjs/operators';
import { environment } from '../../../environments/environment';
import {
  SearchApiResponse,
  AdvancedSearchParams,
} from '../models/pharmacy.model';

const CACHE_PREFIX = 'pharmageocm_search_';
const CACHE_TTL_MS = 5 * 60 * 1000; // 5 minutes

interface CacheEntry {
  data:      SearchApiResponse;
  timestamp: number;
}

@Injectable({ providedIn: 'root' })
export class SearchService {

  private readonly http    = inject(HttpClient);
  private readonly baseUrl = environment.apiUrl;

  // ─── Recherche simple ──────────────────────────────────────────────────────

  searchMedications(
    query:  string,
    lat:    number,
    lng:    number,
    radius: number,
    page    = 1,
    limit   = 9
  ): Observable<SearchApiResponse> {
    const params = new HttpParams()
      .set('q',      query)
      .set('lat',    lat.toString())
      .set('lng',    lng.toString())
      .set('radius', radius.toString())
      .set('page',   page.toString())
      .set('limit',  limit.toString());

    return this.http
      .get<SearchApiResponse>(`${this.baseUrl}/search`, { params })
      .pipe(tap(res => { if (res.success) this._cacheWrite(query, res); }));
  }

  // ─── Recherche avancée ────────────────────────────────────────────────────

  searchAdvanced(params: AdvancedSearchParams): Observable<SearchApiResponse> {
    let p = new HttpParams()
      .set('lat',   params.lat.toString())
      .set('lng',   params.lng.toString())
      .set('page',  (params.page  ?? 1).toString())
      .set('limit', (params.limit ?? 9).toString());

    if (params.q)            p = p.set('q',            params.q);
    if (params.radius)       p = p.set('radius',       params.radius.toString());
    if (params.category)     p = p.set('category',     params.category);
    if (params.availability) p = p.set('availability', params.availability);
    if (params.sortBy)       p = p.set('sort_by',      params.sortBy);

    return this.http
      .get<SearchApiResponse>(`${this.baseUrl}/search/advanced`, { params: p });
  }

  // ─── Suggestions autocomplete ─────────────────────────────────────────────

  getSuggestions(query: string): Observable<string[]> {
    const params = new HttpParams().set('q', query).set('limit', '6');
    return this.http
      .get<{ success: boolean; data: { suggestions: string[] }; message: string }>(
        `${this.baseUrl}/search/suggestions`,
        { params }
      )
      .pipe(
        map(res => (res.success ? res.data.suggestions : [])),
        catchError(() => of([]))
      );
  }

  // ─── Géolocalisation GPS ──────────────────────────────────────────────────

  getUserPosition(): Promise<{ lat: number; lng: number }> {
    return new Promise((resolve, reject) => {
      if (!navigator.geolocation) { reject(new Error('Géolocalisation non supportée')); return; }
      navigator.geolocation.getCurrentPosition(
        pos => resolve({ lat: pos.coords.latitude, lng: pos.coords.longitude }),
        err => reject(err),
        { timeout: 8000, maximumAge: 60_000 }
      );
    });
  }

  // ─── Historique de recherches récentes ───────────────────────────────────

  private readonly RECENT_KEY = 'pharmageocm_recent_searches';

  getRecentSearches(): { query: string; timestamp: number }[] {
    try {
      const raw = localStorage.getItem(this.RECENT_KEY);
      if (!raw) return [];
      return JSON.parse(raw) as { query: string; timestamp: number }[];
    } catch {
      return [];
    }
  }

  addRecentSearch(query: string): void {
    if (!query.trim()) return;
    const existing = this.getRecentSearches()
      .filter(s => s.query.toLowerCase() !== query.toLowerCase())
      .slice(0, 9); // garde les 9 plus récents
    const updated = [{ query: query.trim(), timestamp: Date.now() }, ...existing];
    try {
      localStorage.setItem(this.RECENT_KEY, JSON.stringify(updated));
    } catch { /* quota */ }
  }

  // ─── Cache hors ligne ─────────────────────────────────────────────────────

  getOfflineResults(query: string): SearchApiResponse | null {
    const entry = this._cacheRead(query);
    if (!entry) return null;
    if (Date.now() - entry.timestamp > CACHE_TTL_MS * 12) return null; // offline tolerance: 1h
    return entry.data;
  }

  private _cacheWrite(query: string, data: SearchApiResponse): void {
    try {
      const entry: CacheEntry = { data, timestamp: Date.now() };
      sessionStorage.setItem(CACHE_PREFIX + query.toLowerCase(), JSON.stringify(entry));
    } catch { /* quota exceeded — silently ignore */ }
  }

  private _cacheRead(query: string): CacheEntry | null {
    try {
      const raw = sessionStorage.getItem(CACHE_PREFIX + query.toLowerCase());
      if (!raw) return null;
      return JSON.parse(raw) as CacheEntry;
    } catch { return null; }
  }
}
