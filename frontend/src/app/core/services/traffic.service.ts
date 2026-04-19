// PharmaGeo CM — Traffic Service
import { Injectable, inject } from '@angular/core';
import { Observable, map } from 'rxjs';
import { ApiService } from './api.service';
import { ApiResponse } from '../models/user.model';

export interface RouteInfo {
  distance_meters: number;
  distance_km: number;
  duration_seconds: number;
  duration_minutes: number;
  duration_in_traffic_seconds: number;
  duration_in_traffic_minutes: number;
  traffic_delay_seconds: number;
  traffic_delay_minutes: number;
  traffic_level: 'light' | 'moderate' | 'heavy' | 'severe';
  summary: string;
  steps: Array<{
    instruction: string;
    distance_m: number;
    duration_s: number;
  }>;
  warnings: string[];
  has_traffic_data: boolean;
}

export interface TrafficResponse {
  success: boolean;
  data: RouteInfo | null;
  message: string;
  fallback: boolean;
}

export interface TrafficStatus {
  location: {
    lat: number;
    lng: number;
    radius_km: number;
  };
  current_hour: number;
  traffic_level: 'light' | 'moderate' | 'heavy' | 'severe';
  description: string;
  tip: string;
  color: string;
}

@Injectable({ providedIn: 'root' })
export class TrafficService {
  private api = inject(ApiService);

  /**
   * Get route with traffic information
   */
  getRouteWithTraffic(
    originLat: number,
    originLng: number,
    destLat: number,
    destLng: number,
    mode: 'driving' | 'walking' | 'bicycling' = 'driving'
  ): Observable<TrafficResponse> {
    return this.api.get<TrafficResponse>('/traffic/route', {
      origin_lat: originLat,
      origin_lng: originLng,
      dest_lat: destLat,
      dest_lng: destLng,
      mode,
      departure_time: 'now',
    }).pipe(
      map((response: ApiResponse<TrafficResponse>) => response.data)
    );
  }

  /**
   * Get traffic status for an area
   */
  getTrafficStatus(lat: number, lng: number, radiusKm: number = 5): Observable<TrafficStatus> {
    return this.api.get<{data: TrafficStatus}>('/traffic/status', {
      lat,
      lng,
      radius_km: radiusKm,
    }).pipe(
      map((response: ApiResponse<{data: TrafficStatus}>) => response.data.data)
    );
  }

  /**
   * Get traffic color class for UI
   */
  getTrafficColorClass(trafficLevel: string): string {
    const colors: Record<string, string> = {
      light: 'traffic--green',
      moderate: 'traffic--orange',
      heavy: 'traffic--red',
      severe: 'traffic--darkred',
    };
    return colors[trafficLevel] || 'traffic--green';
  }

  /**
   * Get traffic emoji
   */
  getTrafficEmoji(trafficLevel: string): string {
    const emojis: Record<string, string> = {
      light: '🟢',
      moderate: '🟠',
      heavy: '🔴',
      severe: '🚨',
    };
    return emojis[trafficLevel] || '🟢';
  }

  /**
   * Get traffic label in French
   */
  getTrafficLabel(trafficLevel: string): string {
    const labels: Record<string, string> = {
      light: 'Fluide',
      moderate: 'Modéré',
      heavy: 'Dense',
      severe: 'Très dense',
    };
    return labels[trafficLevel] || 'Inconnu';
  }

  /**
   * Generate Google Maps URL with traffic layer
   */
  generateGoogleMapsUrl(
    originLat: number,
    originLng: number,
    destLat: number,
    destLng: number
  ): string {
    return `https://www.google.com/maps/dir/?api=1&origin=${originLat},${originLng}&destination=${destLat},${destLng}&travelmode=driving&traffic_model=best_guess`;
  }
}
