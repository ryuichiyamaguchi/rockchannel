#!/usr/bin/env python3
"""
Geocode 307 csv_only gyms using Google Places Find Place API.
Reads from cross-reference-results.json, outputs geocoded-new-gyms.json.
"""

import json
import re
import time
import sys
import os
import urllib.request
import urllib.parse
from collections import defaultdict

# Paths
BASE_DIR = "/Users/ryuichi/Desktop/cc-company"
INPUT_FILE = os.path.join(BASE_DIR, "data/cross-reference-results.json")
OUTPUT_FILE = os.path.join(BASE_DIR, "data/geocoded-new-gyms.json")
ENV_FILE = os.path.join(BASE_DIR, ".env")

# Prefecture code mapping (JIS X 0401)
PREFECTURE_CODES = {
    "北海道": 1, "青森県": 2, "岩手県": 3, "宮城県": 4, "秋田県": 5,
    "山形県": 6, "福島県": 7, "茨城県": 8, "栃木県": 9, "群馬県": 10,
    "埼玉県": 11, "千葉県": 12, "東京都": 13, "神奈川県": 14, "新潟県": 15,
    "富山県": 16, "石川県": 17, "福井県": 18, "山梨県": 19, "長野県": 20,
    "岐阜県": 21, "静岡県": 22, "愛知県": 23, "三重県": 24, "滋賀県": 25,
    "京都府": 26, "大阪府": 27, "兵庫県": 28, "奈良県": 29, "和歌山県": 30,
    "鳥取県": 31, "島根県": 32, "岡山県": 33, "広島県": 34, "山口県": 35,
    "徳島県": 36, "香川県": 37, "愛媛県": 38, "高知県": 39, "福岡県": 40,
    "佐賀県": 41, "長崎県": 42, "熊本県": 43, "大分県": 44, "宮崎県": 45,
    "鹿児島県": 46, "沖縄県": 47,
}


def load_api_key():
    """Load Google API key from .env file."""
    with open(ENV_FILE, "r") as f:
        for line in f:
            line = line.strip()
            if line.startswith("GOOGLE_PLACES_API_KEY="):
                return line.split("=", 1)[1]
    raise ValueError("GOOGLE_PLACES_API_KEY not found in .env")


def extract_city(address, prefecture_name):
    """Extract city name from Japanese address."""
    # Remove postal code
    addr = re.sub(r"〒?\d{3}-?\d{4}\s*", "", address)
    # Remove prefecture
    addr = addr.replace(prefecture_name, "", 1).strip()
    # Match city/ward/town/village patterns
    m = re.match(r"([^\d]+?[市区町村郡])", addr)
    if m:
        return m.group(1)
    return ""


def sanitize_slug(name):
    """Create a URL-safe slug from gym name."""
    # Replace full-width spaces and special chars
    s = name.lower()
    s = re.sub(r"[（）()【】\[\]「」『』・、。，．]", "", s)
    s = re.sub(r"[\s\u3000]+", "-", s)  # spaces to hyphens
    s = re.sub(r"[^\w\u3040-\u309F\u30A0-\u30FF\u4E00-\u9FFF\uFF00-\uFFEF-]", "", s)
    s = re.sub(r"-+", "-", s).strip("-")
    return s


def geocode_address(address, api_key, fallback_prefix=None):
    """
    Geocode a Japanese address using Google Places Find Place API.
    Returns (lat, lng) or (None, None) on failure.
    """
    base_url = "https://maps.googleapis.com/maps/api/place/findplacefromtext/json"

    # First attempt: full address
    params = urllib.parse.urlencode({
        "input": address,
        "inputtype": "textquery",
        "fields": "geometry",
        "key": api_key,
        "language": "ja",
    })
    try:
        req = urllib.request.Request(f"{base_url}?{params}")
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if data["status"] == "OK" and data.get("candidates"):
            loc = data["candidates"][0]["geometry"]["location"]
            return loc["lat"], loc["lng"]

        # Fallback: try with prefecture + city portion
        if fallback_prefix:
            time.sleep(0.1)
            params = urllib.parse.urlencode({
                "input": fallback_prefix,
                "inputtype": "textquery",
                "fields": "geometry",
                "key": api_key,
                "language": "ja",
            })
            req = urllib.request.Request(f"{base_url}?{params}")
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            if data["status"] == "OK" and data.get("candidates"):
                loc = data["candidates"][0]["geometry"]["location"]
                return loc["lat"], loc["lng"]

    except Exception as e:
        print(f"  API error: {e}", file=sys.stderr, flush=True)

    return None, None


def build_fallback_address(address, prefecture_name):
    """Build a simplified fallback address from prefecture + city."""
    addr = re.sub(r"〒?\d{3}-?\d{4}\s*", "", address)
    # Try to get just prefecture + city/ward
    m = re.match(r".*?(" + re.escape(prefecture_name) + r"[^\d]+?[市区町村郡])", addr)
    if m:
        return m.group(1)
    return prefecture_name


def main():
    api_key = load_api_key()
    print(f"API key loaded: {api_key[:10]}...", flush=True)

    # Load input data
    with open(INPUT_FILE, "r") as f:
        data = json.load(f)

    csv_only = data["csv_only"]
    total = len(csv_only)
    print(f"Total gyms to geocode: {total}", flush=True)

    results = []
    success_count = 0
    fail_count = 0
    prefecture_stats = defaultdict(lambda: {"success": 0, "fail": 0})

    for i, gym in enumerate(csv_only):
        name = gym["name"]
        prefecture = gym["prefecture"]
        address = gym.get("address", "").strip()
        website = gym.get("website", "").strip() or None
        instagram = gym.get("instagram", "").strip() or None
        company = gym.get("company", "").strip() or None
        prefecture_code = PREFECTURE_CODES.get(prefecture, 0)

        lat, lng = None, None

        if address:
            # Build fallback address
            fallback = build_fallback_address(address, prefecture)
            lat, lng = geocode_address(address, api_key, fallback_prefix=fallback)
        else:
            # Try geocoding with just the gym name + prefecture
            query = f"{prefecture} {name}"
            lat, lng = geocode_address(query, api_key)

        if lat is not None:
            success_count += 1
            prefecture_stats[prefecture]["success"] += 1
        else:
            fail_count += 1
            prefecture_stats[prefecture]["fail"] += 1

        # Extract city from address
        city = extract_city(address, prefecture) if address else ""

        # Build slug
        slug_name = sanitize_slug(name)
        slug = f"{prefecture_code}-{slug_name}" if slug_name else f"{prefecture_code}-gym-{gym['idx']}"

        entry = {
            "google_place_id": None,
            "name": name,
            "address": address if address else None,
            "lat": lat,
            "lng": lng,
            "types": ["climbing_gym"],
            "prefecture_code": prefecture_code,
            "prefecture_name": prefecture,
            "city": city,
            "slug": slug,
            "data_source": "user_csv",
            "collected_at": "2026-03-26T00:00:00.000Z",
            "phone": None,
            "website": website,
            "google_rating": None,
            "google_rating_count": None,
            "google_maps_url": None,
            "business_status": "OPERATIONAL",
            "hours_raw": None,
            "instagram": instagram,
            "company": company,
            "csv_verified": True,
        }
        results.append(entry)

        # Progress logging
        if (i + 1) % 50 == 0 or (i + 1) == total:
            print(f"Progress: {i + 1}/{total} — Success: {success_count}, Failed: {fail_count}", flush=True)

        # Rate limiting
        time.sleep(0.1)

    # Save results
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"\nResults saved to {OUTPUT_FILE}")

    # Print summary
    print(f"\n{'='*60}")
    print(f"GEOCODING SUMMARY")
    print(f"{'='*60}")
    print(f"Total gyms:       {total}")
    print(f"Geocoded OK:      {success_count}")
    print(f"Failed:           {fail_count}")
    print(f"Success rate:     {success_count/total*100:.1f}%")
    print(f"\nBy Prefecture:")
    print(f"{'Prefecture':<12} {'OK':>5} {'Fail':>5} {'Total':>6}")
    print(f"{'-'*30}")
    for pref in sorted(prefecture_stats.keys(), key=lambda p: PREFECTURE_CODES.get(p, 99)):
        s = prefecture_stats[pref]
        t = s["success"] + s["fail"]
        print(f"{pref:<12} {s['success']:>5} {s['fail']:>5} {t:>6}")


if __name__ == "__main__":
    main()
