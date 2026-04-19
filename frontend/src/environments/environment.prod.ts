// Nathanael Ketsiam — PharmaGeo CM — environment.prod.ts
export const environment = {
  production: true,
  apiUrl: 'https://api.pharmageo.cm/api/v1',   // ← préfixe /api/v1 en production
  wsUrl: 'wss://api.pharmageo.cm/ws',
  mapTileUrl: 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
  defaultLat: 3.8480,
  defaultLng: 11.5021,
  cameroonBounds: { minLat: 1.6, maxLat: 13.1, minLng: 8.4, maxLng: 16.2 },
  stockFreshnessHours: { fresh: 6, stale: 24, old: 72 },
  whatsappBaseUrl: 'https://wa.me/'
};

