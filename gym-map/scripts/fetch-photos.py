#!/usr/bin/env python3
"""
Fetch photo references from Google Places API for gyms with google_place_id.
Adds photo_url field to gyms-verified.json.
"""

import json
import time
import sys
import urllib.request
import urllib.parse
from pathlib import Path

BASE = Path("/Users/ryuichi/Desktop/cc-company")
GYMS_FILE = BASE / "data" / "gyms-verified.json"

# Load API key
with open(BASE / ".env") as f:
    for line in f:
        if line.startswith("GOOGLE_PLACES_API_KEY="):
            API_KEY = line.strip().split("=", 1)[1]
            break


def get_place_photo_ref(place_id: str) -> "str | None":
    """Get first photo reference from Google Places Details API."""
    url = "https://places.googleapis.com/v1/places/" + place_id
    headers = {
        "X-Goog-Api-Key": API_KEY,
        "X-Goog-FieldMask": "photos",
    }
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        photos = data.get("photos", [])
        if photos:
            # Return the photo resource name
            return photos[0].get("name")
    except Exception as e:
        print(f"  Error for {place_id}: {e}", file=sys.stderr, flush=True)
    return None


def get_photo_url(photo_name: str, max_width: int = 800) -> "str | None":
    """Get photo URI from Places Photos API (New)."""
    url = f"https://places.googleapis.com/v1/{photo_name}/media?maxWidthPx={max_width}&key={API_KEY}&skipHttpRedirect=true"
    try:
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data.get("photoUri")
    except Exception as e:
        print(f"  Photo URL error: {e}", file=sys.stderr, flush=True)
    return None


def main():
    with open(GYMS_FILE) as f:
        gyms = json.load(f)

    # Filter gyms with place_id
    with_id = [(i, g) for i, g in enumerate(gyms) if g.get("google_place_id")]
    print(f"Gyms with place_id: {len(with_id)}/{len(gyms)}", flush=True)

    photo_count = 0
    fail_count = 0

    for idx, (i, gym) in enumerate(with_id):
        place_id = gym["google_place_id"]

        # Get photo reference
        photo_name = get_place_photo_ref(place_id)
        if not photo_name:
            fail_count += 1
            if (idx + 1) % 50 == 0:
                print(f"Progress: {idx + 1}/{len(with_id)} — photos: {photo_count}, no photo: {fail_count}", flush=True)
            time.sleep(0.05)
            continue

        # Get actual photo URL
        photo_url = get_photo_url(photo_name)
        if photo_url:
            gyms[i]["photo_url"] = photo_url
            photo_count += 1
        else:
            fail_count += 1

        if (idx + 1) % 50 == 0 or (idx + 1) == len(with_id):
            print(f"Progress: {idx + 1}/{len(with_id)} — photos: {photo_count}, no photo: {fail_count}", flush=True)

        time.sleep(0.05)

    # Save
    with open(GYMS_FILE, "w", encoding="utf-8") as f:
        json.dump(gyms, f, ensure_ascii=False, indent=2)

    print(f"\nDone! Photos added: {photo_count}/{len(with_id)}")
    print(f"Total gyms with photo_url: {sum(1 for g in gyms if g.get('photo_url'))}")


if __name__ == "__main__":
    main()
