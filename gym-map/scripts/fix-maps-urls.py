#!/usr/bin/env python3
"""
Fix Google Maps URLs to use clean place_id-based format.
For gyms without place_id, generate search URLs from name + address.
"""

import json
import urllib.parse
from pathlib import Path

BASE = Path("/Users/ryuichi/Desktop/cc-company")
GYMS_FILE = BASE / "data" / "gyms-verified.json"


def main():
    with open(GYMS_FILE) as f:
        gyms = json.load(f)

    updated = 0
    generated = 0

    for i, gym in enumerate(gyms):
        place_id = gym.get("google_place_id")
        current_url = gym.get("google_maps_url", "")

        if place_id:
            # If URL already comes from the lookup script (googleMapsUri), keep it
            # Otherwise generate clean place_id URL
            if "place_id:" in current_url:
                continue  # Already clean format
            if "maps.google.com" in current_url and "cid=" in current_url:
                # Old cid format - replace with place_id format
                gyms[i]["google_maps_url"] = f"https://www.google.com/maps/place/?q=place_id:{place_id}"
                updated += 1
            elif not current_url:
                gyms[i]["google_maps_url"] = f"https://www.google.com/maps/place/?q=place_id:{place_id}"
                generated += 1
        else:
            # No place_id - use search URL
            name = gym.get("name", "")
            address = gym.get("address", "")
            query = f"{name} {address}".strip()
            if query:
                encoded = urllib.parse.quote(query)
                gyms[i]["google_maps_url"] = f"https://www.google.com/maps/search/?api=1&query={encoded}"
                generated += 1

    # Save
    with open(GYMS_FILE, "w", encoding="utf-8") as f:
        json.dump(gyms, f, ensure_ascii=False, indent=2)
        f.write("\n")

    # Stats
    with_url = sum(1 for g in gyms if g.get("google_maps_url"))
    print(f"Updated (cid → place_id): {updated}")
    print(f"Generated (new): {generated}")
    print(f"Total with Maps URL: {with_url}/{len(gyms)}")

    # Sample output
    print(f"\nSamples:")
    for g in gyms[:3]:
        print(f"  {g['name']}: {g.get('google_maps_url', 'N/A')[:80]}")
    # Show a search URL example
    for g in gyms:
        if g.get("google_maps_url", "").startswith("https://www.google.com/maps/search"):
            print(f"  {g['name']}: {g['google_maps_url'][:80]}...")
            break


if __name__ == "__main__":
    main()
