#!/usr/bin/env python3
"""
Geocode 307 csv_only gyms using Google Geocoding API.
"""

import json
import re
import time
import sys
import os
import urllib.request
import urllib.parse
from collections import defaultdict

BASE_DIR = "/Users/ryuichi/Desktop/cc-company"
INPUT_FILE = os.path.join(BASE_DIR, "data/cross-reference-results.json")
OUTPUT_FILE = os.path.join(BASE_DIR, "data/geocoded-new-gyms.json")
ENV_FILE = os.path.join(BASE_DIR, ".env")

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
    with open(ENV_FILE, "r") as f:
        for line in f:
            line = line.strip()
            if line.startswith("GOOGLE_PLACES_API_KEY="):
                return line.split("=", 1)[1]
    raise ValueError("GOOGLE_PLACES_API_KEY not found in .env")


def geocode(address, api_key):
    """Geocode using Google Geocoding API. Returns (lat, lng) or (None, None)."""
    base_url = "https://maps.googleapis.com/maps/api/geocode/json"
    params = urllib.parse.urlencode({
        "address": address,
        "key": api_key,
        "language": "ja",
        "region": "jp",
    })
    try:
        req = urllib.request.Request(
            f"{base_url}?{params}",
            headers={"User-Agent": "RockChannel-GymMap/1.0"}
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if data["status"] == "OK" and data.get("results"):
            loc = data["results"][0]["geometry"]["location"]
            return loc["lat"], loc["lng"]
        if data["status"] == "REQUEST_DENIED":
            print(f"  API ERROR: {data.get('error_message', 'REQUEST_DENIED')}", file=sys.stderr, flush=True)
            return None, None
        if data["status"] == "ZERO_RESULTS":
            return None, None
    except Exception as e:
        print(f"  Network error: {e}", file=sys.stderr, flush=True)
    return None, None


def extract_city(address, prefecture_name):
    addr = re.sub(r"〒?\d{3}-?\d{4}\s*", "", address)
    addr = addr.replace(prefecture_name, "", 1).strip()
    m = re.match(r"([^\d]+?[市区町村郡])", addr)
    return m.group(1) if m else ""


def sanitize_slug(name):
    s = name.lower()
    s = re.sub(r"[（）()【】\[\]「」『』・、。，．/／]", "", s)
    s = re.sub(r"[\s\u3000]+", "-", s)
    s = re.sub(r"[^\w\u3040-\u309F\u30A0-\u30FF\u4E00-\u9FFF\uFF00-\uFFEF-]", "", s)
    s = re.sub(r"-+", "-", s).strip("-")
    return s


def main():
    api_key = load_api_key()

    with open(INPUT_FILE, "r") as f:
        data = json.load(f)

    csv_only = data["csv_only"]
    total = len(csv_only)
    print(f"Total gyms to geocode: {total}", flush=True)

    # Test API first with a known address
    print("Testing API with known address...", flush=True)
    test_lat, test_lng = geocode("東京都渋谷区神宮前1-1", api_key)
    if test_lat is None:
        print("ERROR: Geocoding API test failed. Check API key and billing.", file=sys.stderr, flush=True)
        # Try to get more info
        base_url = "https://maps.googleapis.com/maps/api/geocode/json"
        params = urllib.parse.urlencode({"address": "Tokyo", "key": api_key})
        req = urllib.request.Request(f"{base_url}?{params}")
        with urllib.request.urlopen(req, timeout=10) as resp:
            result = json.loads(resp.read().decode("utf-8"))
        print(f"API response: {json.dumps(result, indent=2)[:500]}", file=sys.stderr, flush=True)
        sys.exit(1)
    print(f"API test OK: ({test_lat}, {test_lng})", flush=True)

    results = []
    success_count = 0
    fail_count = 0
    pref_stats = defaultdict(lambda: {"success": 0, "fail": 0})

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
            # Clean address for geocoding (remove 〒 prefix formatting)
            clean_addr = re.sub(r"〒", "", address).strip()
            lat, lng = geocode(clean_addr, api_key)

            # Fallback: try with gym name + prefecture
            if lat is None:
                time.sleep(0.1)
                lat, lng = geocode(f"{prefecture} {name}", api_key)

        if lat is not None:
            success_count += 1
            pref_stats[prefecture]["success"] += 1
        else:
            fail_count += 1
            pref_stats[prefecture]["fail"] += 1
            if (i + 1) <= 5:  # Log first few failures
                print(f"  FAILED: {name} | {address}", flush=True)

        city = extract_city(address, prefecture) if address else ""
        slug_name = sanitize_slug(name)
        slug = f"{prefecture_code}-{slug_name}" if slug_name else f"{prefecture_code}-gym-{gym['idx']}"

        entry = {
            "google_place_id": None,
            "name": name,
            "address": address or None,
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

        if (i + 1) % 50 == 0 or (i + 1) == total:
            print(f"Progress: {i + 1}/{total} — OK: {success_count}, Fail: {fail_count}", flush=True)

        time.sleep(0.1)  # Rate limit

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"\n{'='*60}")
    print(f"GEOCODING SUMMARY")
    print(f"{'='*60}")
    print(f"Total: {total} | OK: {success_count} | Fail: {fail_count} | Rate: {success_count/total*100:.1f}%")
    print(f"\nBy Prefecture:")
    for pref in sorted(pref_stats.keys(), key=lambda p: PREFECTURE_CODES.get(p, 99)):
        s = pref_stats[pref]
        print(f"  {pref}: {s['success']} OK / {s['fail']} fail")


if __name__ == "__main__":
    main()
