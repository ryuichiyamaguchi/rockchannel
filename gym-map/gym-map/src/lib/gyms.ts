// Server-only data layer. Loads the bundled dataset at build time,
// normalizes it, and exposes lookups used by the SSG pages.
// Logic ported from backend/src/data.ts and backend/src/routes/gyms.ts.

import { createHash } from "crypto";
import gymsData from "@/data/gyms-verified.json";
import type { ClimbingType, Gym, GymView, NearbyGym } from "./types";

// Infer climbing disciplines from the gym name. Defaults to bouldering.
export function inferTypes(name: string): ClimbingType[] {
  const n = name.toLowerCase();
  const t: ClimbingType[] = [];
  if (n.includes("ボルダリング") || n.includes("bouldering") || n.includes("boulder")) {
    t.push("bouldering");
  }
  if (n.includes("リード") || n.includes("lead") || n.includes("ロープ")) {
    t.push("lead");
  }
  if (t.length === 0) t.push("bouldering");
  return t;
}

// Haversine distance in meters.
export function distanceM(lat1: number, lng1: number, lat2: number, lng2: number): number {
  const R = 6371000;
  const toRad = (d: number) => (d * Math.PI) / 180;
  const dLat = toRad(lat2 - lat1);
  const dLng = toRad(lng2 - lng1);
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLng / 2) ** 2;
  return R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

const DAY_MAP: Record<string, string> = {
  Monday: "月曜日",
  Tuesday: "火曜日",
  Wednesday: "水曜日",
  Thursday: "木曜日",
  Friday: "金曜日",
  Saturday: "土曜日",
  Sunday: "日曜日",
};

// Localize raw opening hours: JP weekdays, 12h->24h, "Closed"->定休日, " – "->"〜".
export function localizeHours(hours: string[] | null | undefined): string[] | null {
  if (!hours || hours.length === 0) return null;
  return hours.map((h) => {
    let line = h;
    for (const [en, ja] of Object.entries(DAY_MAP)) {
      line = line.replace(en, ja);
    }
    line = line.replace("Closed", "定休日");
    // "1:00 – 11:00 PM" -> "13:00 – 23:00"
    line = line.replace(/(\d{1,2}):(\d{2})\s*(AM|PM)/gi, (_, hh: string, mm: string, ap: string) => {
      let hour = parseInt(hh, 10);
      const ampm = ap.toUpperCase();
      if (ampm === "PM" && hour !== 12) hour += 12;
      if (ampm === "AM" && hour === 12) hour = 0;
      return `${hour}:${mm}`;
    });
    line = line.replace(" – ", "〜");
    return line;
  });
}

// --- ASCII slug generation -------------------------------------------------
// URLs must be pure ASCII: Japanese folder names corrupt under FTP transfer
// and mac(NFD)->Linux(NFC) normalization, which previously 404'd 83% of pages.
// The scheme is deterministic and stable (same input -> same slug regardless
// of record order or dataset size), and ASCII-guaranteed by construction.

// Extract a readable ASCII fragment from a name: keep [a-z0-9], turn every
// other run (incl. all Japanese) into a single hyphen, trim. May be "".
function asciiFragment(name: string): string {
  return name
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .replace(/-+/g, "-");
}

// Deterministic short id from a stable key. Prefer google_place_id (stable,
// present for 319 records); otherwise derive from immutable fields so the id
// never shifts when the dataset grows or reorders.
function stableShortId(g: Gym): string {
  const key = g.google_place_id ?? `name:${g.name}|addr:${g.address ?? ""}|ll:${g.lat},${g.lng}`;
  return createHash("sha1").update(key).digest("hex").slice(0, 8);
}

// Build a pure-ASCII slug. Readability is best-effort (gym names with Latin
// characters keep them); the trailing stable id guarantees ASCII safety,
// uniqueness, and stability. Japanese-only names fall back to "gym".
// Romaji transliteration is intentionally avoided: proper-noun kanji readings
// (e.g. 十勝, 釧路) cannot be derived deterministically without a dictionary,
// so correctness/stability is prioritized over guessed readability.
function buildAsciiSlug(g: Gym): string {
  const pref = g.prefecture_code ?? 0;
  const frag = asciiFragment(g.name);
  const sid = stableShortId(g);
  return frag ? `${pref}-${frag}-${sid}` : `${pref}-gym-${sid}`;
}

// Load + normalize once at module scope (build time). Slugs are regenerated as
// ASCII; the dedupe counter handles the rare id collision deterministically by
// processing records in stable dataset order.
function loadGyms(): Gym[] {
  const raw = gymsData as Gym[];
  const seen = new Map<string, number>();
  return raw.map((g) => {
    let slug = buildAsciiSlug(g);
    const count = seen.get(slug) ?? 0;
    seen.set(slug, count + 1);
    if (count > 0) slug = `${slug}-${count + 1}`; // unique-ify collisions
    return {
      ...g,
      slug,
      instagram: g.instagram ?? null,
      company: g.company ?? null,
      photo_url: g.photo_url ?? null,
      photos: g.photos ?? null,
    };
  });
}

const GYMS: Gym[] = loadGyms();
const GYM_BY_SLUG = new Map(GYMS.map((g) => [g.slug, g]));

export function getAllGyms(): Gym[] {
  return GYMS;
}

export function getGymBySlug(slug: string): Gym | undefined {
  return GYM_BY_SLUG.get(slug);
}

export function getAllSlugs(): string[] {
  return GYMS.map((g) => g.slug);
}

// Nearest gyms to the given gym: exclude self, sort by distance, take top N.
export function getNearbyGyms(gym: Gym, limit = 5): NearbyGym[] {
  return GYMS.filter((g) => g.slug !== gym.slug)
    .map((g) => ({ g, d: distanceM(gym.lat, gym.lng, g.lat, g.lng) }))
    .sort((a, b) => a.d - b.d)
    .slice(0, limit)
    .map((x) => ({
      slug: x.g.slug,
      name: x.g.name,
      distance_m: Math.round(x.d),
      lat: x.g.lat,
      lng: x.g.lng,
    }));
}

// Project a raw Gym into the trimmed presentation view.
export function toView(gym: Gym): GymView {
  return {
    slug: gym.slug,
    name: gym.name,
    address: gym.address,
    prefecture_code: gym.prefecture_code,
    prefecture_name: gym.prefecture_name,
    city: gym.city,
    lat: gym.lat,
    lng: gym.lng,
    climbing_types: inferTypes(gym.name),
    phone: gym.phone ?? null,
    website: gym.website ?? null,
    instagram: gym.instagram ?? null,
    company: gym.company ?? null,
    photo_url: gym.photo_url ?? null,
    google_rating: gym.google_rating ?? null,
    google_rating_count: gym.google_rating_count ?? null,
    google_maps_url: gym.google_maps_url ?? null,
    hours: localizeHours(gym.hours_raw),
  };
}

export function getAllViews(): GymView[] {
  return GYMS.map(toView);
}
