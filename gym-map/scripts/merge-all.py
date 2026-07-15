#!/usr/bin/env python3
"""
Final merge: combine all data sources into updated gyms-verified.json.

Sources:
1. gyms-verified.json (already enriched with Instagram for 58 matched entries)
2. web-verify-results.json (classification of 166 existing-only gyms)
3. geocoded-new-gyms.json (307 new gyms from CSV)

Logic:
- Keep existing gyms classified as verified_climbing or likely_climbing
- Remove not_climbing gyms
- Handle uncertain gyms (keep with flag)
- Add all 307 new geocoded gyms
- Remove duplicates by name+address proximity
"""

import json
from pathlib import Path

BASE = Path("/Users/ryuichi/Desktop/cc-company")

# Load all data
with open(BASE / "data" / "gyms-verified.json") as f:
    existing = json.load(f)

with open(BASE / "data" / "web-verify-results.json") as f:
    verify = json.load(f)

with open(BASE / "data" / "geocoded-new-gyms.json") as f:
    new_gyms = json.load(f)

with open(BASE / "data" / "cross-reference-results.json") as f:
    xref = json.load(f)

# Build sets of existing indices to remove
# not_climbing entries from web verification
not_climbing_names = {g["name"] for g in verify.get("not_climbing", [])}
uncertain_names = {g["name"] for g in verify.get("uncertain", [])}

# Manual decisions for uncertain cases (from secretary's analysis):
# - Cloud Nine 所沢 -> keep (famous bouldering gym)
# - EVERFiT24 船橋 -> remove (fitness gym)
# - THE STONE SESSION TOKYO -> keep (bouldering facility)
# - モリパークスポーツ ウォール＆スタジオ -> keep (climbing wall facility)
MANUAL_REMOVE = {"EVERFiT24 船橋習志野店"}  # match by partial name
MANUAL_KEEP = {"Cloud Nine", "STONE SESSION", "モリパーク"}

# Build index of existing-only gyms by name for lookup
existing_only_indices = {g["idx"] for g in xref["existing_only"]}
matched_indices = {m["existing_idx"] for m in xref["matched"]}

print(f"=== INPUT ===")
print(f"Existing gyms: {len(existing)}")
print(f"  - CSV-matched (enriched): {len(matched_indices)}")
print(f"  - Existing-only: {len(existing_only_indices)}")
print(f"New geocoded gyms: {len(new_gyms)}")
print(f"Web verify: climbing={len(verify.get('verified_climbing', []))}, "
      f"likely={len(verify.get('likely_climbing', []))}, "
      f"not_climbing={len(verify.get('not_climbing', []))}, "
      f"uncertain={len(verify.get('uncertain', []))}")

# Step 1: Filter existing gyms
filtered_existing = []
removed = []

for i, gym in enumerate(existing):
    name = gym["name"]

    # Always keep CSV-matched gyms
    if i in matched_indices:
        filtered_existing.append(gym)
        continue

    # Check if this is an existing-only gym that was web-verified
    if i in existing_only_indices:
        # Check not_climbing
        if name in not_climbing_names:
            removed.append({"name": name, "reason": "not_climbing (web verify)"})
            continue

        # Check manual decisions
        should_remove = any(rm in name for rm in MANUAL_REMOVE)
        if should_remove:
            removed.append({"name": name, "reason": "manual removal (fitness gym)"})
            continue

        # Check uncertain - keep but flag
        if name in uncertain_names:
            should_keep = any(mk in name for mk in MANUAL_KEEP)
            if should_keep:
                gym["verification_status"] = "manual_keep"
            else:
                gym["verification_status"] = "uncertain"

        # Keep all others (verified_climbing + likely_climbing)
        filtered_existing.append(gym)
    else:
        # Shouldn't happen, but keep just in case
        filtered_existing.append(gym)

print(f"\n=== FILTERING ===")
print(f"Existing kept: {len(filtered_existing)}")
print(f"Existing removed: {len(removed)}")
for r in removed:
    print(f"  - {r['name']}: {r['reason']}")

# Step 2: Merge new gyms
# Check for potential duplicates between new and existing (by name similarity)
from difflib import SequenceMatcher
import unicodedata
import re

def norm(s):
    s = unicodedata.normalize("NFKC", s).lower()
    s = re.sub(r'[\s　・\-–（）()\[\]【】]', '', s)
    return s

existing_names = {norm(g["name"]) for g in filtered_existing}
existing_coords = [(g.get("lat"), g.get("lng")) for g in filtered_existing if g.get("lat")]

def is_near(lat1, lng1, lat2, lng2, threshold_km=0.3):
    """Check if two points are within threshold_km."""
    if any(v is None for v in [lat1, lng1, lat2, lng2]):
        return False
    # Rough distance calc for Japan
    dlat = abs(lat1 - lat2) * 111
    dlng = abs(lng1 - lng2) * 91
    return (dlat**2 + dlng**2)**0.5 < threshold_km

added_new = []
skipped_dup = []

for gym in new_gyms:
    gn = norm(gym["name"])

    # Check exact name duplicate
    if gn in existing_names:
        skipped_dup.append({"name": gym["name"], "reason": "exact name duplicate"})
        continue

    # Check proximity duplicate (same area, similar name)
    is_dup = False
    for eg in filtered_existing:
        if eg.get("lat") and gym.get("lat"):
            if is_near(eg["lat"], eg["lng"], gym["lat"], gym["lng"]):
                name_sim = SequenceMatcher(None, norm(eg["name"]), gn).ratio()
                if name_sim > 0.6:
                    skipped_dup.append({
                        "name": gym["name"],
                        "reason": f"proximity dup: {eg['name']} (sim={name_sim:.2f})"
                    })
                    is_dup = True
                    break
    if is_dup:
        continue

    added_new.append(gym)
    existing_names.add(gn)

print(f"\n=== NEW GYMS ===")
print(f"Added: {len(added_new)}")
print(f"Skipped (duplicate): {len(skipped_dup)}")
for d in skipped_dup[:10]:
    print(f"  - {d['name']}: {d['reason']}")
if len(skipped_dup) > 10:
    print(f"  ... and {len(skipped_dup) - 10} more")

# Step 3: Combine
final = filtered_existing + added_new

# Sort by prefecture_code, then name
final.sort(key=lambda g: (g.get("prefecture_code", 99), g.get("name", "")))

print(f"\n=== FINAL RESULT ===")
print(f"Total gyms: {len(final)}")

# Prefecture distribution
from collections import Counter
pref_counts = Counter(g.get("prefecture_name", "不明") for g in final)
print(f"Prefectures covered: {len(pref_counts)}")
for pref, count in pref_counts.most_common():
    print(f"  {pref}: {count}")

# Data source distribution
source_counts = Counter(g.get("data_source", "unknown") for g in final)
print(f"\nBy data source:")
for src, count in source_counts.most_common():
    print(f"  {src}: {count}")

# Instagram coverage
insta_count = sum(1 for g in final if g.get("instagram"))
print(f"\nInstagram coverage: {insta_count}/{len(final)} ({insta_count/len(final)*100:.0f}%)")

# Save
# Backup original
import shutil
backup_path = BASE / "data" / "gyms-verified.backup.json"
shutil.copy2(BASE / "data" / "gyms-verified.json", backup_path)
print(f"\nBackup saved to {backup_path}")

with open(BASE / "data" / "gyms-verified.json", "w", encoding="utf-8") as f:
    json.dump(final, f, ensure_ascii=False, indent=2)
print(f"Updated gyms-verified.json: {len(final)} gyms")

# Save removal/skip log
log = {
    "removed_existing": removed,
    "skipped_new_duplicates": skipped_dup,
    "final_count": len(final),
    "from_existing": len(filtered_existing),
    "from_csv_new": len(added_new),
}
with open(BASE / "data" / "merge-log.json", "w", encoding="utf-8") as f:
    json.dump(log, f, ensure_ascii=False, indent=2)
print(f"Merge log saved to data/merge-log.json")
