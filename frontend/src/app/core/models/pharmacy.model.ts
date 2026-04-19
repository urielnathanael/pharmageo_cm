// Nathanael Ketsiam — PharmaGeo CM — pharmacy.model.ts (extrait étendu)
// Ajouter/fusionner dans : src/app/core/models/pharmacy.model.ts

export type MedicationCategory =
  | 'antibiotique'
  | 'analgesique'
  | 'antiinflammatoire'
  | 'antipaludeen'
  | 'antihypertenseur'
  | 'vitamines'
  | 'autre';

export type AvailabilityFilter = 'available' | 'out' | 'order';

export type SortOption = 'distance' | 'price' | 'freshness';

export interface Medication {
  id:          number;
  name:        string;           // ex: "Doliprane 1000mg"
  dci:         string;           // ex: "PARACÉTAMOL"
  laboratory?: string;           // ex: "SANOFI"
  category?:   MedicationCategory;
  unit?:       string;           // ex: "comprimés"
}

export interface Pharmacy {
  id:               number;
  name:             string;
  latitude:         number;
  longitude:        number;
  phone?:           string;
  whatsapp_number?: string;   // alias WhatsApp
  city:             string;
  quarter?:         string;
  address?:         string;   // adresse complète
  verified:         boolean;
  is_verified?:     boolean;  // alias backend (même valeur que verified)
}

// ─── Stock (utilisé par stocks.component & pharmacy-detail) ──────────────────
export interface Stock {
  id:             number;
  medication_id:  number;
  medication:     Medication;
  pharmacy_id:    number;
  quantity:       number;
  on_order:       boolean;
  price_fcfa:     number;
  updated_at:     string;
  freshness?:     string;
}

export interface SearchResult {
  id:           number;
  medication:   Medication;
  pharmacy:     Pharmacy;
  quantity:     number;          // 0 = rupture
  on_order:     boolean;         // true = sur commande
  price_fcfa:   number;
  distance_km:  number;
  freshness?:   string;          // 'fresh' | 'stale' | 'old' | 'unreliable'
  updated_at?:  string;          // ISO 8601
}

export interface SearchApiResponse {
  success: boolean;
  data: {
    results: SearchResult[];
    total:   number;
    page:    number;
    pages:   number;
  };
  message: string;
}

export interface AdvancedSearchParams {
  q?:            string;
  lat:           number;
  lng:           number;
  radius?:       number;
  category?:     MedicationCategory;
  availability?: AvailabilityFilter;
  sortBy?:       SortOption;
  page?:         number;
  limit?:        number;
}

// ─── Villes Cameroun ──────────────────────────────────────────────────────────

export interface Quarter {
  name: string;
  lat:  number;
  lng:  number;
}

export interface CameroonCity {
  name:      string;
  lat:       number;
  lng:       number;
  quarters?: Quarter[];
}

export const CAMEROON_CITIES: CameroonCity[] = [
  {
    name: 'Douala',
    lat: 4.0511,
    lng: 9.7679,
    quarters: [
      { name: 'Akwa',       lat: 4.0552,  lng: 9.7039  },
      { name: 'Bonanjo',    lat: 4.0456,  lng: 9.6987  },
      { name: 'Makepe',     lat: 4.0724,  lng: 9.7412  },
      { name: 'Bonapriso',  lat: 4.0512,  lng: 9.7089  },
      { name: 'Deido',      lat: 4.0689,  lng: 9.7213  },
      { name: 'Ndokotti',   lat: 4.0388,  lng: 9.7321  },
    ]
  },
  {
    name: 'Yaoundé',
    lat: 3.8480,
    lng: 11.5021,
    quarters: [
      { name: 'Centre Ville', lat: 3.8673, lng: 11.5167 },
      { name: 'Bastos',       lat: 3.8823, lng: 11.5126 },
      { name: 'Mvan',         lat: 3.8289, lng: 11.5321 },
      { name: 'Essos',        lat: 3.8634, lng: 11.5391 },
      { name: 'Mokolo',       lat: 3.8798, lng: 11.5023 },
    ]
  },
  { name: 'Bafoussam', lat: 5.4737, lng: 10.4162 },
  { name: 'Bamenda',   lat: 5.9631, lng: 10.1591 },
  { name: 'Garoua',    lat: 9.3013, lng: 13.3922 },
  { name: 'Ngaoundéré', lat: 7.3297, lng: 13.5840 },
  { name: 'Maroua',   lat: 10.5914, lng: 14.3168 },
  { name: 'Bertoua',  lat: 4.5786,  lng: 13.6833 },
  { name: 'Ebolowa',  lat: 2.9000,  lng: 11.1500 },
  { name: 'Kribi',    lat: 2.9390,  lng: 9.9090  },
];
