#!/usr/bin/env python3
"""
Cross-reference existing gyms-verified.json with user-provided CSV.
Produces a detailed matching report.
"""

import csv
import json
import re
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

BASE = Path("/Users/ryuichi/Desktop/cc-company")
VERIFIED_JSON = BASE / "data" / "gyms-verified.json"
USER_CSV = BASE / "ユーザー提供データ" / "climbing_gyms_perfect_final_20260326_sorted.csv"

def normalize(s: str) -> str:
    """Normalize gym name for fuzzy matching."""
    # NFKC normalize (full-width -> half-width, etc.)
    s = unicodedata.normalize("NFKC", s)
    s = s.lower().strip()
    # Remove common suffixes/noise
    for noise in [
        "クライミング ジム", "クライミングジム", "ボルダリングジム",
        "ボルダリング", "climbing gym", "bouldering gym",
        "climbing", "bouldering", " gym", "　", " ",
        "・", "‐", "-", "–", "(", ")", "（", "）",
    ]:
        s = s.replace(noise.lower(), "")
    # Remove whitespace
    s = re.sub(r'\s+', '', s)
    return s

def extract_core_name(name: str) -> str:
    """Extract the core distinctive part of a gym name."""
    s = unicodedata.normalize("NFKC", name).strip()
    # Remove leading/trailing generic words
    s = re.sub(r'^(ボルダリング|クライミング)\s*', '', s)
    s = re.sub(r'\s*(ジム|スタジオ|パーク|ウォール)$', '', s)
    return s.strip()

def similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b).ratio()

def address_match(addr1: str, addr2: str) -> bool:
    """Check if two addresses share the same city/ward area."""
    # Extract postal code or city portion
    a1 = re.sub(r'[〒\s\-−]', '', unicodedata.normalize("NFKC", addr1))
    a2 = re.sub(r'[〒\s\-−]', '', unicodedata.normalize("NFKC", addr2))
    # Compare first 10 chars (usually prefecture + city)
    return a1[:10] == a2[:10] if len(a1) >= 10 and len(a2) >= 10 else False

# Load data
with open(VERIFIED_JSON, encoding="utf-8") as f:
    existing = json.load(f)

csv_gyms = []
with open(USER_CSV, encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    for row in reader:
        csv_gyms.append(row)

print(f"Existing verified: {len(existing)}")
print(f"User CSV: {len(csv_gyms)}")
print()

# Build matching
matched = []       # (existing_idx, csv_idx, score, method)
unmatched_existing = []
unmatched_csv = list(range(len(csv_gyms)))

for ei, eg in enumerate(existing):
    en = normalize(eg["name"])
    best_score = 0
    best_ci = -1
    best_method = ""

    for ci in unmatched_csv:
        cg = csv_gyms[ci]
        cn = normalize(cg["ジム名"])

        # Exact normalized match
        if en == cn:
            best_score = 1.0
            best_ci = ci
            best_method = "exact"
            break

        # Fuzzy name match
        score = similarity(en, cn)
        if score > best_score:
            best_score = score
            best_ci = ci
            best_method = "fuzzy"

        # Also try matching on core name parts
        e_core = normalize(extract_core_name(eg["name"]))
        c_core = normalize(extract_core_name(cg["ジム名"]))
        if e_core and c_core:
            core_score = similarity(e_core, c_core)
            if core_score > best_score:
                best_score = core_score
                best_ci = ci
                best_method = "core"

    # Threshold
    if best_score >= 0.6:
        # Double-check with address if score is borderline
        if best_score < 0.8:
            if address_match(eg.get("address", ""), csv_gyms[best_ci].get("所在地", "")):
                best_method += "+addr"
            else:
                # Low name similarity AND address mismatch -> skip
                unmatched_existing.append(ei)
                continue

        matched.append((ei, best_ci, best_score, best_method))
        unmatched_csv.remove(best_ci)
    else:
        unmatched_existing.append(ei)

# Report
print(f"=== MATCHING RESULTS ===")
print(f"Matched: {len(matched)}")
print(f"Existing only (not in CSV → candidates for removal): {len(unmatched_existing)}")
print(f"CSV only (new gyms to add): {len(unmatched_csv)}")
print()

# Show match quality
exact = sum(1 for _, _, s, m in matched if m == "exact")
high = sum(1 for _, _, s, m in matched if s >= 0.8 and m != "exact")
medium = sum(1 for _, _, s, m in matched if 0.6 <= s < 0.8)
print(f"Match quality: exact={exact}, high(>=0.8)={high}, medium(0.6-0.8)={medium}")
print()

# Show borderline matches for review
print("=== BORDERLINE MATCHES (score < 0.85) ===")
for ei, ci, score, method in sorted(matched, key=lambda x: x[2]):
    if score < 0.85:
        print(f"  {score:.2f} [{method}] '{existing[ei]['name']}' <-> '{csv_gyms[ci]['ジム名']}'")
print()

# Show existing gyms not in CSV (potential false positives)
print("=== EXISTING GYMS NOT IN CSV (candidates for removal) ===")
for ei in unmatched_existing:
    eg = existing[ei]
    print(f"  - {eg['name']} | {eg.get('address', '')[:30]} | website: {eg.get('website', 'N/A')}")
print()

# Show new gyms from CSV by prefecture
print("=== NEW GYMS FROM CSV (not in existing data) ===")
from collections import defaultdict
new_by_pref = defaultdict(list)
for ci in unmatched_csv:
    cg = csv_gyms[ci]
    new_by_pref[cg["都道府県"]].append(cg["ジム名"])

for pref in sorted(new_by_pref.keys()):
    names = new_by_pref[pref]
    print(f"  {pref} ({len(names)}件): {', '.join(names[:5])}{'...' if len(names) > 5 else ''}")

# Save results for next script
results = {
    "matched": [
        {
            "existing_idx": ei,
            "csv_idx": ci,
            "score": score,
            "method": method,
            "existing_name": existing[ei]["name"],
            "csv_name": csv_gyms[ci]["ジム名"],
        }
        for ei, ci, score, method in matched
    ],
    "existing_only": [
        {
            "idx": ei,
            "name": existing[ei]["name"],
            "address": existing[ei].get("address", ""),
            "website": existing[ei].get("website", ""),
            "google_place_id": existing[ei].get("google_place_id", ""),
        }
        for ei in unmatched_existing
    ],
    "csv_only": [
        {
            "idx": ci,
            "name": csv_gyms[ci]["ジム名"],
            "prefecture": csv_gyms[ci]["都道府県"],
            "address": csv_gyms[ci]["所在地"],
            "website": csv_gyms[ci].get("公式ウェブサイト", ""),
            "instagram": csv_gyms[ci].get("Instagramアカウント", ""),
        }
        for ci in unmatched_csv
    ],
}

output_path = BASE / "data" / "cross-reference-results.json"
with open(output_path, "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)
print(f"\nResults saved to {output_path}")
