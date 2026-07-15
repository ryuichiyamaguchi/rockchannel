// Domain types for RockChannel gym data.

// Climbing discipline inferred from the gym name.
export type ClimbingType = "bouldering" | "lead";

// Photo attribution as stored in the source dataset.
export interface PhotoAttribution {
  source: string;
  name?: string;
  uri?: string;
}

// A single photo entry (Google Places).
export interface GymPhoto {
  url: string;
  width?: number;
  attribution?: PhotoAttribution;
}

// Raw gym record as found in gyms-verified.json (measured shape, 509 records).
// Many fields are nullable in the dataset; keep them explicit.
export interface Gym {
  google_place_id: string | null;
  slug: string;
  name: string;
  address: string | null; // 1 record has null in the dataset
  prefecture_code: number | null;
  prefecture_name: string | null;
  city: string;
  lat: number;
  lng: number;
  types?: string[] | null;
  phone?: string | null;
  website?: string | null;
  instagram?: string | null;
  company?: string | null;
  photo_url?: string | null;
  photos?: GymPhoto[] | null;
  google_rating?: number | null;
  google_rating_count?: number | null;
  google_maps_url?: string | null;
  business_status?: string | null;
  hours_raw?: string[] | null;
  data_source?: string;
  collected_at?: string;
  csv_verified?: boolean;
}

// A nearby gym summary attached to a detail view.
export interface NearbyGym {
  slug: string;
  name: string;
  distance_m: number;
  lat: number;
  lng: number;
}

// Normalized, presentation-ready view derived from a Gym.
// Trimmed to the fields the UI actually renders to keep payloads small.
export interface GymView {
  slug: string;
  name: string;
  address: string | null;
  prefecture_code: number | null;
  prefecture_name: string | null;
  city: string;
  lat: number;
  lng: number;
  climbing_types: ClimbingType[];
  phone: string | null;
  website: string | null;
  instagram: string | null;
  company: string | null;
  photo_url: string | null;
  google_rating: number | null;
  google_rating_count: number | null;
  google_maps_url: string | null;
  hours: string[] | null; // localized, or null when no data
}

// A map marker payload (minimal — used by client map component).
export interface GymMarker {
  slug: string;
  name: string;
  address: string | null;
  lat: number;
  lng: number;
  climbing_types: ClimbingType[];
  photo_url: string | null;
}
