#!/usr/bin/env python3
"""
Fetch multiple photos with attribution from Google Places API (New).
Stores up to 5 photos per gym with photographer attribution.
Targets 8 priority prefectures, processes gyms with google_place_id.
"""

import json
import time
import sys
import urllib.request
from pathlib import Path

BASE = Path("/Users/ryuichi/Desktop/cc-company")
GYMS_FILE = BASE / "data" / "gyms-verified.json"
REPORT_FILE = BASE / "data" / "photos-v2-report.json"

PRIORITY_PREFS = ["東京都", "千葉県", "茨城県", "栃木県", "埼玉県", "神奈川県", "静岡県", "群馬県"]
MAX_PHOTOS = 5

# Load API key
with open(BASE / ".env") as f:
    for line in f:
        if line.startswith("GOOGLE_PLACES_API_KEY="):
            API_KEY = line.strip().split("=", 1)[1]
            break


def get_place_photos(place_id: str) -> list:
    """Get photo references with attribution from Places API (New)."""
    url = f"https://places.googleapis.com/v1/places/{place_id}"
    headers = {
        "X-Goog-Api-Key": API_KEY,
        "X-Goog-FieldMask": "photos",
    }
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data.get("photos", [])[:MAX_PHOTOS]
    except Exception as e:
        print(f"  Error fetching photos for {place_id}: {e}", file=sys.stderr, flush=True)
    return []


def get_photo_with_attribution(photo_resource: dict, max_width: int = 800) -> "dict | None":
    """Get photo URL and attribution info."""
    photo_name = photo_resource.get("name", "")
    if not photo_name:
        return None

    # Get photo URI
    url = (f"https://places.googleapis.com/v1/{photo_name}/media"
           f"?maxWidthPx={max_width}&key={API_KEY}&skipHttpRedirect=true")
    try:
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        photo_uri = data.get("photoUri")
        if not photo_uri:
            return None

        # Build attribution from authorAttributions
        authors = photo_resource.get("authorAttributions", [])
        attribution = None
        if authors:
            author = authors[0]
            attribution = {
                "name": author.get("displayName", ""),
                "uri": author.get("uri", ""),
                "source": "Google Maps",
            }

        return {
            "url": photo_uri,
            "width": max_width,
            "attribution": attribution,
        }
    except Exception as e:
        print(f"  Photo URL error for {photo_name}: {e}", file=sys.stderr, flush=True)
    return None


def main():
    with open(GYMS_FILE) as f:
        gyms = json.load(f)

    # Find target gyms in priority prefectures with place_id
    targets = []
    for i, g in enumerate(gyms):
        if (g.get("prefecture_name") in PRIORITY_PREFS
                and g.get("google_place_id")):
            targets.append((i, g))

    print(f"Target gyms: {len(targets)}", flush=True)

    stats = {"photos_added": 0, "gyms_with_photos": 0, "gyms_no_photos": 0}
    no_photo_gyms = []

    for idx, (i, gym) in enumerate(targets):
        place_id = gym["google_place_id"]
        name = gym["name"]

        # Skip if already has photos array with attribution
        if gym.get("photos") and isinstance(gym["photos"], list) and len(gym["photos"]) > 0:
            if gym["photos"][0].get("attribution"):
                stats["gyms_with_photos"] += 1
                if (idx + 1) % 50 == 0:
                    print(f"Progress: {idx + 1}/{len(targets)} — skipped (already has photos)", flush=True)
                continue

        # Get photo references
        photo_refs = get_place_photos(place_id)
        if not photo_refs:
            stats["gyms_no_photos"] += 1
            no_photo_gyms.append({"name": name, "place_id": place_id, "index": i})
            time.sleep(0.05)
            if (idx + 1) % 50 == 0:
                print(f"Progress: {idx + 1}/{len(targets)}", flush=True)
            continue

        # Get each photo with attribution
        photos = []
        for ref in photo_refs:
            photo = get_photo_with_attribution(ref)
            if photo:
                photos.append(photo)
            time.sleep(0.05)

        if photos:
            # Store photos array and keep first as hero photo_url for backward compat
            gyms[i]["photos"] = photos
            gyms[i]["photo_url"] = photos[0]["url"]
            stats["photos_added"] += len(photos)
            stats["gyms_with_photos"] += 1
        else:
            stats["gyms_no_photos"] += 1
            no_photo_gyms.append({"name": name, "place_id": place_id, "index": i})

        if (idx + 1) % 50 == 0 or (idx + 1) == len(targets):
            print(f"Progress: {idx + 1}/{len(targets)} — photos: {stats['photos_added']}, "
                  f"gyms OK: {stats['gyms_with_photos']}, no photo: {stats['gyms_no_photos']}",
                  flush=True)

        time.sleep(0.05)

    # Save updated gyms
    with open(GYMS_FILE, "w", encoding="utf-8") as f:
        json.dump(gyms, f, ensure_ascii=False, indent=2)
        f.write("\n")

    # Save report
    report = {
        "stats": stats,
        "no_photo_gyms": no_photo_gyms,
    }
    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print(f"\n=== SUMMARY ===")
    print(f"Photos added: {stats['photos_added']}")
    print(f"Gyms with photos: {stats['gyms_with_photos']}")
    print(f"Gyms without photos: {stats['gyms_no_photos']}")
    if no_photo_gyms:
        print(f"\nNo photos available:")
        for g in no_photo_gyms:
            print(f"  - {g['name']}")


if __name__ == "__main__":
    main()
