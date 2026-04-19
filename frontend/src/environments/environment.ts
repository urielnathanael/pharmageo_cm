// Nathanael Ketsiam — PharmaGeo CM — environment.ts
export const environment = {
  production: false,
  apiUrl: 'http://localhost:8001/api/v1',   // ← préfixe /api/v1 conforme au skill
  wsUrl: 'ws://localhost:8001/ws',
  mapTileUrl: 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
  defaultLat: 3.8480,
  defaultLng: 11.5021,
  cameroonBounds: { minLat: 1.6, maxLat: 13.1, minLng: 8.4, maxLng: 16.2 },
  stockFreshnessHours: { fresh: 6, stale: 24, old: 72 },
  whatsappBaseUrl: 'https://wa.me/'
};

