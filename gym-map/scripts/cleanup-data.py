#!/usr/bin/env python3
"""
Clean up gyms-verified.json:
1. Merge 9 duplicate pairs (keep the one with more data, merge missing fields)
2. Remove 7 non-gym entries (associations, research institutes, etc.)
"""

import json
import re
import unicodedata
from pathlib import Path
from difflib import SequenceMatcher

BASE = Path("/Users/ryuichi/Desktop/cc-company")
GYMS_FILE = BASE / "data" / "gyms-verified.json"

def norm(s):
    s = unicodedata.normalize("NFKC", s).lower()
    s = re.sub(r"[\s　・\-–（）()\[\]【】｜|/]", "", s)
    return s

def data_richness(g):
    """Score how much useful data a gym entry has."""
    score = 0
    if g.get("google_place_id"): score += 10
    if g.get("photos") and len(g["photos"]) > 0: score += 5 * len(g["photos"])
    elif g.get("photo_url"): score += 3
    if g.get("google_rating"): score += 3
    if g.get("hours_raw"): score += 3
    if g.get("phone"): score += 2
    if g.get("website"): score += 2
    if g.get("instagram"): score += 2
    if g.get("company"): score += 1
    if g.get("google_maps_url"): score += 1
    return score

def merge_gym(primary, secondary):
    """Merge secondary into primary, filling missing fields only."""
    for key in ["instagram", "company", "website", "phone", "google_maps_url"]:
        if not primary.get(key) and secondary.get(key):
            primary[key] = secondary[key]
    # Merge photos
    if not primary.get("photos") and secondary.get("photos"):
        primary["photos"] = secondary["photos"]
    if not primary.get("photo_url") and secondary.get("photo_url"):
        primary["photo_url"] = secondary["photo_url"]
    if secondary.get("csv_verified"):
        primary["csv_verified"] = True
    return primary


# Non-gym entries to remove
REMOVE_NAMES = [
    "公益社団法人 日本山岳・スポーツクライミング協会",
    "（有）日本スポーツクライミング研究所",
    "豊田クライミング協会",
    "クライミングジム",  # generic name, not a real gym
]

# Entries to flag but keep (they are actual climbing places, just oddly named)
# - キッズスタイルクライミング: kids climbing gym
# - 湘南クライミングスクール＆ＭＧ: climbing school with gym
# - 旭市 ボルダリングジムマシラ: fitness gym with bouldering

def main():
    with open(GYMS_FILE) as f:
        gyms = json.load(f)

    original_count = len(gyms)
    removed = []
    merged = []

    # Step 1: Remove non-gyms
    to_remove_indices = set()
    for i, g in enumerate(gyms):
        if g["name"] in REMOVE_NAMES:
            to_remove_indices.add(i)
            removed.append(g["name"])

    # Step 2: Find and merge proximity duplicates
    # Build list of duplicate pairs
    dup_pairs = []
    for i, g1 in enumerate(gyms):
        if i in to_remove_indices or not g1.get("lat"):
            continue
        for j, g2 in enumerate(gyms):
            if j <= i or j in to_remove_indices or not g2.get("lat"):
                continue
            dlat = abs(g1["lat"] - g2["lat"]) * 111000
            dlng = abs(g1["lng"] - g2["lng"]) * 91000
            dist = (dlat**2 + dlng**2)**0.5
            if dist < 200:
                sim = SequenceMatcher(None, norm(g1["name"]), norm(g2["name"])).ratio()
                if sim > 0.5:
                    dup_pairs.append((i, j, dist, sim))

    # Merge duplicates: keep the one with more data
    for i, j, dist, sim in dup_pairs:
        if i in to_remove_indices or j in to_remove_indices:
            continue
        score_i = data_richness(gyms[i])
        score_j = data_richness(gyms[j])
        if score_i >= score_j:
            primary, secondary = i, j
        else:
            primary, secondary = j, i
        gyms[primary] = merge_gym(gyms[primary], gyms[secondary])
        to_remove_indices.add(secondary)
        merged.append(f"{gyms[secondary]['name']} → {gyms[primary]['name']}")

    # Apply removals
    gyms = [g for i, g in enumerate(gyms) if i not in to_remove_indices]

    # Save
    with open(GYMS_FILE, "w", encoding="utf-8") as f:
        json.dump(gyms, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print(f"=== CLEANUP SUMMARY ===")
    print(f"Before: {original_count}")
    print(f"After: {len(gyms)}")
    print(f"Removed (non-gym): {len(removed)}")
    for r in removed:
        print(f"  - {r}")
    print(f"Merged (duplicates): {len(merged)}")
    for m in merged:
        print(f"  - {m}")


if __name__ == "__main__":
    main()
