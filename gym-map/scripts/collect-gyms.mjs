#!/usr/bin/env node
/**
 * RockChannel Gym Data Collector
 *
 * Collects climbing gym data from Google Places API (New) for all 47 prefectures.
 * Outputs structured JSON for database import.
 *
 * Usage:
 *   node scripts/collect-gyms.mjs                     # All prefectures
 *   node scripts/collect-gyms.mjs --prefectures 13,14  # Tokyo + Kanagawa only
 *   node scripts/collect-gyms.mjs --dry-run            # Preview without API calls
 */

import { readFileSync, writeFileSync, existsSync, mkdirSync } from "fs";
import { resolve, dirname } from "path";
import { fileURLToPath } from "url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const DATA_DIR = resolve(__dirname, "../data");
const OUTPUT_FILE = resolve(DATA_DIR, "gyms-raw.json");
const LOG_FILE = resolve(DATA_DIR, "collection-log.json");

// --- Configuration ---
const API_KEY = process.env.GOOGLE_PLACES_API_KEY;
if (!API_KEY) {
  console.error("ERROR: GOOGLE_PLACES_API_KEY not set. Run: source .env");
  process.exit(1);
}

const SEARCH_QUERIES = [
  "クライミングジム",
  "ボルダリングジム",
  "ボルダリング施設",
  "ロッククライミングジム",
  "インドアクライミング",
];

// Large prefectures: split into city/ward-level searches for better coverage
const SUB_AREAS = {
  13: ["渋谷区","新宿区","豊島区","中野区","杉並区","世田谷区","目黒区","品川区","大田区","港区","千代田区","中央区","台東区","墨田区","江東区","足立区","葛飾区","江戸川区","北区","荒川区","板橋区","練馬区","文京区","八王子市","立川市","武蔵野市","三鷹市","府中市","調布市","町田市","多摩市"],
  27: ["大阪市","堺市","東大阪市","豊中市","吹田市","枚方市","高槻市","茨木市"],
  23: ["名古屋市","豊田市","一宮市","岡崎市","春日井市","豊橋市"],
  14: ["横浜市","川崎市","相模原市","藤沢市","鎌倉市","厚木市","大和市","横須賀市"],
  11: ["さいたま市","川口市","所沢市","川越市","越谷市","草加市","春日部市","上尾市"],
  12: ["千葉市","船橋市","柏市","松戸市","市川市","浦安市","習志野市","八千代市"],
};

// Rate limiting: max 10 requests per second
const RATE_LIMIT_MS = 150;
let requestCount = 0;

// 47 prefectures with search center coordinates
const PREFECTURES = [
  { code: 1, name: "北海道", lat: 43.0642, lng: 141.3469 },
  { code: 2, name: "青森県", lat: 40.8244, lng: 140.7400 },
  { code: 3, name: "岩手県", lat: 39.7036, lng: 141.1527 },
  { code: 4, name: "宮城県", lat: 38.2688, lng: 140.8721 },
  { code: 5, name: "秋田県", lat: 39.7186, lng: 140.1024 },
  { code: 6, name: "山形県", lat: 38.2404, lng: 140.3633 },
  { code: 7, name: "福島県", lat: 37.7503, lng: 140.4676 },
  { code: 8, name: "茨城県", lat: 36.3419, lng: 140.4468 },
  { code: 9, name: "栃木県", lat: 36.5658, lng: 139.8836 },
  { code: 10, name: "群馬県", lat: 36.3911, lng: 139.0608 },
  { code: 11, name: "埼玉県", lat: 35.8569, lng: 139.6489 },
  { code: 12, name: "千葉県", lat: 35.6047, lng: 140.1233 },
  { code: 13, name: "東京都", lat: 35.6762, lng: 139.6503 },
  { code: 14, name: "神奈川県", lat: 35.4478, lng: 139.6425 },
  { code: 15, name: "新潟県", lat: 37.9026, lng: 139.0236 },
  { code: 16, name: "富山県", lat: 36.6953, lng: 137.2114 },
  { code: 17, name: "石川県", lat: 36.5947, lng: 136.6256 },
  { code: 18, name: "福井県", lat: 36.0652, lng: 136.2217 },
  { code: 19, name: "山梨県", lat: 35.6642, lng: 138.5684 },
  { code: 20, name: "長野県", lat: 36.2378, lng: 138.1812 },
  { code: 21, name: "岐阜県", lat: 35.3912, lng: 136.7223 },
  { code: 22, name: "静岡県", lat: 34.9769, lng: 138.3831 },
  { code: 23, name: "愛知県", lat: 35.1802, lng: 136.9066 },
  { code: 24, name: "三重県", lat: 34.7303, lng: 136.5086 },
  { code: 25, name: "滋賀県", lat: 35.0045, lng: 135.8686 },
  { code: 26, name: "京都府", lat: 35.0116, lng: 135.7681 },
  { code: 27, name: "大阪府", lat: 34.6937, lng: 135.5023 },
  { code: 28, name: "兵庫県", lat: 34.6913, lng: 135.1830 },
  { code: 29, name: "奈良県", lat: 34.6851, lng: 135.8328 },
  { code: 30, name: "和歌山県", lat: 34.2260, lng: 135.1675 },
  { code: 31, name: "鳥取県", lat: 35.5039, lng: 134.2383 },
  { code: 32, name: "島根県", lat: 35.4723, lng: 133.0505 },
  { code: 33, name: "岡山県", lat: 34.6618, lng: 133.9344 },
  { code: 34, name: "広島県", lat: 34.3966, lng: 132.4596 },
  { code: 35, name: "山口県", lat: 34.1860, lng: 131.4714 },
  { code: 36, name: "徳島県", lat: 34.0658, lng: 134.5593 },
  { code: 37, name: "香川県", lat: 34.3401, lng: 134.0434 },
  { code: 38, name: "愛媛県", lat: 33.8416, lng: 132.7661 },
  { code: 39, name: "高知県", lat: 33.5597, lng: 133.5311 },
  { code: 40, name: "福岡県", lat: 33.5902, lng: 130.4017 },
  { code: 41, name: "佐賀県", lat: 33.2494, lng: 130.2988 },
  { code: 42, name: "長崎県", lat: 32.7448, lng: 129.8737 },
  { code: 43, name: "熊本県", lat: 32.7898, lng: 130.7417 },
  { code: 44, name: "大分県", lat: 33.2382, lng: 131.6126 },
  { code: 45, name: "宮崎県", lat: 31.9111, lng: 131.4239 },
  { code: 46, name: "鹿児島県", lat: 31.5602, lng: 130.5581 },
  { code: 47, name: "沖縄県", lat: 26.3344, lng: 127.8056 },
];

// --- Helpers ---

function sleep(ms) {
  return new Promise((r) => setTimeout(r, ms));
}

async function placesTextSearch(query, fieldMask) {
  await sleep(RATE_LIMIT_MS);
  requestCount++;

  const res = await fetch(
    "https://places.googleapis.com/v1/places:searchText",
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": API_KEY,
        "X-Goog-FieldMask": fieldMask,
      },
      body: JSON.stringify({
        textQuery: query,
        languageCode: "ja",
        maxResultCount: 20,
      }),
    }
  );

  if (!res.ok) {
    const err = await res.json();
    throw new Error(`Places API error: ${res.status} - ${err.error?.message}`);
  }

  return res.json();
}

async function placesDetail(placeId, fieldMask) {
  await sleep(RATE_LIMIT_MS);
  requestCount++;

  const res = await fetch(
    `https://places.googleapis.com/v1/places/${placeId}`,
    {
      headers: {
        "X-Goog-Api-Key": API_KEY,
        "X-Goog-FieldMask": fieldMask,
      },
    }
  );

  if (!res.ok) {
    const err = await res.json();
    throw new Error(
      `Places Detail error: ${res.status} - ${err.error?.message}`
    );
  }

  return res.json();
}

function slugify(name, prefecture) {
  // Simple slug: remove special chars, convert to lowercase
  const base = name
    .replace(/[\s　]+/g, "-")
    .replace(/[（）()【】\[\]]/g, "")
    .replace(/[^\w\u3000-\u9FFF\u30A0-\u30FF\u3040-\u309F-]/g, "")
    .toLowerCase();
  const prefEn =
    PREFECTURES.find((p) => p.name === prefecture)?.code
      .toString()
      .padStart(2, "0") || "00";
  return `${prefEn}-${base}`.slice(0, 200);
}

function extractPrefecture(address) {
  for (const pref of PREFECTURES) {
    if (address.includes(pref.name)) return pref;
  }
  return null;
}

function extractCity(address, prefName) {
  // Extract city/ward from Japanese address
  const afterPref = address.split(prefName)[1] || "";
  const match = afterPref.match(
    /^(.+?[市区町村郡])/
  );
  return match ? match[1] : "";
}

// --- Main Collection Logic ---

function isClimbingPlace(name, types) {
  const n = (name || "").toLowerCase();
  return (
    n.includes("クライミング") ||
    n.includes("ボルダリング") ||
    n.includes("climbing") ||
    n.includes("bouldering") ||
    n.includes("ロッキー") ||
    n.includes("ボルダー") ||
    (types || []).some((t) => t === "gym" || t === "sports_complex")
  );
}

async function collectByPrefecture(pref) {
  const allPlaces = new Map(); // placeId -> data (dedup)
  const subAreas = SUB_AREAS[pref.code];

  // Build search targets: prefecture-level + sub-area level
  const targets = [pref.name];
  if (subAreas) {
    for (const area of subAreas) {
      targets.push(`${pref.name}${area}`);
    }
  }

  for (const target of targets) {
    for (const query of SEARCH_QUERIES) {
      const searchQuery = `${query} ${target}`;
      try {
        const result = await placesTextSearch(
          searchQuery,
          "places.id,places.displayName,places.formattedAddress,places.location,places.types"
        );

        if (!result.places) continue;

        for (const place of result.places) {
          const name = place.displayName?.text || "";
          if (isClimbingPlace(name, place.types) && !allPlaces.has(place.id)) {
            allPlaces.set(place.id, {
              google_place_id: place.id,
              name: place.displayName?.text,
              address: place.formattedAddress,
              lat: place.location?.latitude,
              lng: place.location?.longitude,
              types: place.types,
            });
          }
        }
      } catch (err) {
        console.error(`  Error searching "${searchQuery}": ${err.message}`);
      }
    }
  }

  return Array.from(allPlaces.values());
}

async function enrichWithDetails(gym) {
  try {
    const detail = await placesDetail(
      gym.google_place_id,
      [
        "id",
        "nationalPhoneNumber",
        "websiteUri",
        "rating",
        "userRatingCount",
        "regularOpeningHours",
        "googleMapsUri",
        "businessStatus",
      ].join(",")
    );

    return {
      ...gym,
      phone: detail.nationalPhoneNumber || null,
      website: detail.websiteUri || null,
      google_rating: detail.rating || null,
      google_rating_count: detail.userRatingCount || null,
      google_maps_url: detail.googleMapsUri || null,
      business_status: detail.businessStatus || null,
      hours_raw: detail.regularOpeningHours?.weekdayDescriptions || null,
    };
  } catch (err) {
    console.error(`  Error enriching ${gym.name}: ${err.message}`);
    return gym;
  }
}

// --- CLI ---

async function main() {
  const args = process.argv.slice(2);
  const isDryRun = args.includes("--dry-run");
  const prefArg = args.find((a) => a.startsWith("--prefectures="));
  const skipDetails = args.includes("--skip-details");

  let targetPrefs = PREFECTURES;
  if (prefArg) {
    const codes = prefArg
      .split("=")[1]
      .split(",")
      .map(Number);
    targetPrefs = PREFECTURES.filter((p) => codes.includes(p.code));
  }

  console.log("=== RockChannel Gym Data Collector ===");
  console.log(`Target: ${targetPrefs.length} prefectures`);
  console.log(`Dry run: ${isDryRun}`);
  console.log(`Skip details: ${skipDetails}`);
  console.log("");

  if (isDryRun) {
    console.log("Prefectures to process:");
    targetPrefs.forEach((p) => console.log(`  ${p.code} ${p.name}`));
    console.log(
      `\nEstimated API calls: ~${targetPrefs.length * SEARCH_QUERIES.length} (search) + ~${targetPrefs.length * 10} (details)`
    );
    return;
  }

  if (!existsSync(DATA_DIR)) mkdirSync(DATA_DIR, { recursive: true });

  // Load existing data if any
  let existingGyms = [];
  if (existsSync(OUTPUT_FILE)) {
    existingGyms = JSON.parse(readFileSync(OUTPUT_FILE, "utf-8"));
    console.log(`Loaded ${existingGyms.length} existing gyms`);
  }
  const existingIds = new Set(existingGyms.map((g) => g.google_place_id));

  const allGyms = [...existingGyms];
  const stats = { prefectures: 0, newGyms: 0, enriched: 0, errors: 0 };

  for (const pref of targetPrefs) {
    console.log(`\n[${pref.code}/${targetPrefs.length}] ${pref.name}...`);

    const gyms = await collectByPrefecture(pref);
    const newGyms = gyms.filter((g) => !existingIds.has(g.google_place_id));
    console.log(
      `  Found ${gyms.length} gyms (${newGyms.length} new)`
    );

    // Enrich new gyms with details
    for (const gym of newGyms) {
      const pref = extractPrefecture(gym.address);
      gym.prefecture_code = pref?.code || null;
      gym.prefecture_name = pref?.name || null;
      gym.city = extractCity(gym.address, pref?.name || "");
      gym.slug = slugify(gym.name, pref?.name || "");
      gym.data_source = "google_places";
      gym.collected_at = new Date().toISOString();

      if (!skipDetails) {
        const enriched = await enrichWithDetails(gym);
        Object.assign(gym, enriched);
        stats.enriched++;
      }

      existingIds.add(gym.google_place_id);
      allGyms.push(gym);
      stats.newGyms++;
    }

    stats.prefectures++;

    // Save progress after each prefecture
    writeFileSync(OUTPUT_FILE, JSON.stringify(allGyms, null, 2), "utf-8");
  }

  // Save final log
  const log = {
    completed_at: new Date().toISOString(),
    total_gyms: allGyms.length,
    new_gyms: stats.newGyms,
    enriched: stats.enriched,
    prefectures_processed: stats.prefectures,
    api_requests: requestCount,
  };
  writeFileSync(LOG_FILE, JSON.stringify(log, null, 2), "utf-8");

  console.log("\n=== Collection Complete ===");
  console.log(`Total gyms: ${allGyms.length}`);
  console.log(`New gyms: ${stats.newGyms}`);
  console.log(`API requests: ${requestCount}`);
  console.log(`Output: ${OUTPUT_FILE}`);
}

main().catch((err) => {
  console.error("Fatal error:", err);
  process.exit(1);
});
