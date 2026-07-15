#!/usr/bin/env python3
"""
Look up Google Place IDs for gyms that don't have one.
Uses Places API (New) Text Search to find by name + address.
Targets 8 priority prefectures.
"""

import json
import time
import sys
import urllib.request
import urllib.parse
from pathlib import Path

BASE = Path("/Users/ryuichi/Desktop/cc-company")
GYMS_FILE = BASE / "data" / "gyms-verified.json"
OUTPUT_FILE = BASE / "data" / "place-id-lookup-results.json"

PRIORITY_PREFS = ["東京都", "千葉県", "茨城県", "栃木県", "埼玉県", "神奈川県", "静岡県", "群馬県"]

# Load API key
with open(BASE / ".env") as f:
    for line in f:
        if line.startswith("GOOGLE_PLACES_API_KEY="):
            API_KEY = line.strip().split("=", 1)[1]
            break


def text_search(query: str) -> "dict | None":
    """Search for a place using Places API (New) Text Search."""
    url = "https://places.googleapis.com/v1/places:searchText"
    body = json.dumps({
        "textQuery": query,
        "languageCode": "ja",
        "regionCode": "jp",
        "maxResultCount": 1,
    }).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": API_KEY,
        "X-Goog-FieldMask": "places.id,places.displayName,places.formattedAddress,places.googleMapsUri,places.types",
    }
    try:
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        places = data.get("places", [])
        if places:
            return places[0]
    except Exception as e:
        print(f"  API error: {e}", file=sys.stderr, flush=True)
    return None


def is_climbing_related(place: dict) -> bool:
    """Check if the place types suggest it's a climbing/sports facility."""
    types = place.get("types", [])
    # Accept broad categories - we already know these are climbing gyms from CSV
    ok_types = {"gym", "sports_complex", "fitness_center", "health",
                "point_of_interest", "establishment", "sports_activity_location"}
    # Reject obvious non-matches
    bad_types = {"restaurant", "cafe", "bar", "lodging", "hotel",
                 "shopping_mall", "grocery_store", "hospital"}
    if any(t in bad_types for t in types):
        return False
    return True


def main():
    with open(GYMS_FILE) as f:
        gyms = json.load(f)

    # Find target gyms
    targets = []
    for i, g in enumerate(gyms):
        if g.get("prefecture_name") in PRIORITY_PREFS and not g.get("google_place_id"):
            targets.append((i, g))

    print(f"Target gyms without Place ID: {len(targets)}", flush=True)

    results = {"found": [], "not_found": [], "rejected": []}
    found_count = 0

    for idx, (i, gym) in enumerate(targets):
        name = gym["name"]
        address = gym.get("address", "")
        prefecture = gym.get("prefecture_name", "")

        # Strategy 1: name + address
        query = f"{name} {address}" if address else f"{name} {prefecture}"
        place = text_search(query)

        # Strategy 2: if not found, try name + prefecture only
        if not place and address:
            time.sleep(0.1)
            place = text_search(f"{name} {prefecture}")

        if place:
            place_id = place["id"]
            maps_uri = place.get("googleMapsUri", "")
            display_name = place.get("displayName", {}).get("text", "")

            if is_climbing_related(place):
                gyms[i]["google_place_id"] = place_id
                gyms[i]["google_maps_url"] = maps_uri
                results["found"].append({
                    "gym_name": name,
                    "place_id": place_id,
                    "matched_name": display_name,
                    "maps_uri": maps_uri,
                    "gym_index": i,
                })
                found_count += 1
            else:
                results["rejected"].append({
                    "gym_name": name,
                    "matched_name": display_name,
                    "types": place.get("types", []),
                    "reason": "non-climbing types",
                })
        else:
            results["not_found"].append({"gym_name": name, "address": address})

        if (idx + 1) % 20 == 0 or (idx + 1) == len(targets):
            print(f"Progress: {idx + 1}/{len(targets)} — found: {found_count}", flush=True)

        time.sleep(0.15)  # Rate limit

    # Save updated gyms
    with open(GYMS_FILE, "w", encoding="utf-8") as f:
        json.dump(gyms, f, ensure_ascii=False, indent=2)
        f.write("\n")

    # Save lookup results
    results["summary"] = {
        "total_searched": len(targets),
        "found": len(results["found"]),
        "not_found": len(results["not_found"]),
        "rejected": len(results["rejected"]),
    }
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print(f"\n=== SUMMARY ===")
    print(f"Found: {len(results['found'])}")
    print(f"Not found: {len(results['not_found'])}")
    print(f"Rejected (non-climbing): {len(results['rejected'])}")

    if results["not_found"]:
        print(f"\nNot found:")
        for g in results["not_found"]:
            print(f"  - {g['gym_name']}")

    if results["rejected"]:
        print(f"\nRejected:")
        for g in results["rejected"]:
            print(f"  - {g['gym_name']} → {g['matched_name']} ({g['types']})")


if __name__ == "__main__":
    main()
