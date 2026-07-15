#!/usr/bin/env python3
"""
Cross-reference v2: improved matching with false-positive exclusion.
Outputs cross-reference-results.json for downstream scripts.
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

# Known false matches to block (existing_name_fragment, csv_name_fragment)
BLOCK_PAIRS = [
    ("マッドロック", "ヘッドロック"),
    ("N Rock", "ROCK UP"),
    ("攀", "ハンピ"),
    ("オルコ", "オズ"),
]

# Names too generic to match by name alone (require address match)
GENERIC_NAMES = {"クライミングジム", "クライミングウォール", "ボルダリングジム"}

# Same chain different location = not a match
def is_same_chain_diff_location(n1: str, n2: str, a1: str, a2: str) -> bool:
    """Detect same chain name with different store suffix."""
    # Check if names share a base but differ in location suffix
    store_pattern = r'(.+?)\s*(店|支店|[\u4e00-\u9fff]{1,3}店)$'
    m1 = re.search(store_pattern, unicodedata.normalize("NFKC", n1))
    m2 = re.search(store_pattern, unicodedata.normalize("NFKC", n2))
    if m1 and m2:
        base1, loc1 = m1.group(1), m1.group(2)
        base2, loc2 = m2.group(1), m2.group(2)
        if similarity(normalize(base1), normalize(base2)) > 0.8 and loc1 != loc2:
            if not address_overlap(a1, a2):
                return True
    return False

def normalize(s: str) -> str:
    """Normalize gym name for fuzzy matching."""
    s = unicodedata.normalize("NFKC", s)
    s = s.lower().strip()
    # Remove common noise words
    for noise in [
        "クライミング ジム", "クライミングジム", "ボルダリングジム",
        "ボルダリング", "climbing gym", "bouldering gym",
        "climbing", "bouldering", " gym", "＆", "&",
        "　", "・", "‐", "-", "–", "(", ")", "（", "）",
        "【", "】", "「", "」", "ショップ",
    ]:
        s = s.replace(noise.lower(), "")
    s = re.sub(r'\s+', '', s)
    return s

def normalize_light(s: str) -> str:
    """Light normalization preserving more structure."""
    s = unicodedata.normalize("NFKC", s)
    s = s.lower().strip()
    s = re.sub(r'[（）()\[\]【】\s　]+', '', s)
    return s

def similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b).ratio()

def is_blocked(ename: str, cname: str) -> bool:
    for efrag, cfrag in BLOCK_PAIRS:
        if efrag in ename and cfrag in cname:
            return True
        if cfrag in ename and efrag in cname:
            return True
    return False

def postal_code(addr: str) -> str:
    """Extract postal code from address."""
    m = re.search(r'〒?(\d{3})-?(\d{4})', unicodedata.normalize("NFKC", addr))
    return m.group(1) + m.group(2) if m else ""

def address_overlap(addr1: str, addr2: str) -> bool:
    """Check if addresses share postal code or city area."""
    p1, p2 = postal_code(addr1), postal_code(addr2)
    if p1 and p2:
        # Same first 5 digits of postal code = same area
        return p1[:5] == p2[:5]
    # Fallback: compare normalized address prefix
    a1 = re.sub(r'[〒\s\-−日本、]', '', unicodedata.normalize("NFKC", addr1))
    a2 = re.sub(r'[〒\s\-−日本、]', '', unicodedata.normalize("NFKC", addr2))
    return a1[:8] == a2[:8] if len(a1) >= 8 and len(a2) >= 8 else False

# Load data
with open(VERIFIED_JSON, encoding="utf-8") as f:
    existing = json.load(f)

csv_gyms = []
with open(USER_CSV, encoding="utf-8-sig") as f:
    for row in csv.DictReader(f):
        csv_gyms.append(row)

print(f"Existing: {len(existing)} | CSV: {len(csv_gyms)}")

# Pre-compute normalized names
existing_norm = [(normalize(g["name"]), normalize_light(g["name"])) for g in existing]
csv_norm = [(normalize(g["ジム名"]), normalize_light(g["ジム名"])) for g in csv_gyms]

# Two-pass matching
matched = []
csv_used = set()
unmatched_existing_set = set()

# Pass 1: High confidence (exact or near-exact normalized match)
for ei, (en, el) in enumerate(existing_norm):
    best_score = 0
    best_ci = -1
    best_method = ""

    for ci, (cn, cl) in enumerate(csv_norm):
        if ci in csv_used:
            continue
        if is_blocked(existing[ei]["name"], csv_gyms[ci]["ジム名"]):
            continue

        # Exact normalized
        if en == cn and en:
            best_score = 1.0
            best_ci = ci
            best_method = "exact"
            break

        # Light normalized exact
        if el == cl and el:
            score = 0.95
            if score > best_score:
                best_score = score
                best_ci = ci
                best_method = "light_exact"

        # Fuzzy on normalized
        score = similarity(en, cn) if en and cn else 0
        if score > best_score:
            best_score = score
            best_ci = ci
            best_method = "fuzzy"

        # Fuzzy on light normalized
        score_l = similarity(el, cl) if el and cl else 0
        if score_l > best_score:
            best_score = score_l
            best_ci = ci
            best_method = "fuzzy_light"

    # Require high name similarity OR (medium + address match)
    if best_ci >= 0:
        e_addr = existing[ei].get("address", "")
        c_addr = csv_gyms[best_ci].get("所在地", "")
        addr_ok = address_overlap(e_addr, c_addr)

        # Block generic names without address match
        e_base = normalize(existing[ei]["name"])
        if e_base in {normalize(g) for g in GENERIC_NAMES} and not addr_ok:
            unmatched_existing_set.add(ei)
            continue

        # Block same chain different location
        if is_same_chain_diff_location(
            existing[ei]["name"], csv_gyms[best_ci]["ジム名"], e_addr, c_addr
        ):
            unmatched_existing_set.add(ei)
            continue

        # For high-confidence fuzzy matches, still verify address if available
        if best_score >= 0.85:
            # Extra check: if both have addresses and they don't overlap, lower confidence
            if e_addr and c_addr and not addr_ok and best_score < 0.95:
                # Different area, might be different gym with similar name
                unmatched_existing_set.add(ei)
                continue
            matched.append((ei, best_ci, best_score, best_method))
            csv_used.add(best_ci)
        elif best_score >= 0.55 and addr_ok:
            matched.append((ei, best_ci, best_score, best_method + "+addr"))
            csv_used.add(best_ci)

# Collect results
matched_existing = {m[0] for m in matched}
unmatched_existing = [i for i in range(len(existing)) if i not in matched_existing]
unmatched_csv = [i for i in range(len(csv_gyms)) if i not in csv_used]

print(f"\nMatched: {len(matched)}")
print(f"Existing only: {len(unmatched_existing)}")
print(f"CSV only: {len(unmatched_csv)}")

# Quality breakdown
exact = sum(1 for *_, m in matched if "exact" in m and "fuzzy" not in m)
high = sum(1 for _, _, s, m in matched if s >= 0.85 and "exact" not in m)
medium = sum(1 for _, _, s, _ in matched if s < 0.85)
print(f"Quality: exact/light_exact={exact}, high_fuzzy={high}, medium+addr={medium}")

# Show all matches for verification
print("\n=== ALL MATCHES ===")
for ei, ci, score, method in sorted(matched, key=lambda x: x[2]):
    flag = " ⚠️" if score < 0.85 else ""
    print(f"  {score:.2f} [{method}] '{existing[ei]['name']}' <-> '{csv_gyms[ci]['ジム名']}'{flag}")

# Show sample of existing-only
print(f"\n=== EXISTING ONLY (sample, {len(unmatched_existing)} total) ===")
for ei in unmatched_existing[:10]:
    eg = existing[ei]
    print(f"  - {eg['name']} | {eg.get('website', 'N/A')[:50]}")
print(f"  ... and {max(0, len(unmatched_existing)-10)} more")

# New gyms by prefecture
print(f"\n=== CSV ONLY by prefecture ({len(unmatched_csv)} total) ===")
from collections import defaultdict
new_by_pref = defaultdict(int)
for ci in unmatched_csv:
    new_by_pref[csv_gyms[ci]["都道府県"]] += 1
for pref, count in sorted(new_by_pref.items(), key=lambda x: -x[1]):
    print(f"  {pref}: {count}")

# Save results
results = {
    "matched": [
        {
            "existing_idx": ei,
            "csv_idx": ci,
            "score": round(score, 3),
            "method": method,
            "existing_name": existing[ei]["name"],
            "csv_name": csv_gyms[ci]["ジム名"],
            "csv_instagram": csv_gyms[ci].get("Instagramアカウント", ""),
            "csv_company": csv_gyms[ci].get("運営会社", ""),
            "csv_website": csv_gyms[ci].get("公式ウェブサイト", ""),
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
            "phone": existing[ei].get("phone", ""),
            "lat": existing[ei].get("lat"),
            "lng": existing[ei].get("lng"),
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
            "company": csv_gyms[ci].get("運営会社", ""),
            "research_status": csv_gyms[ci].get("リサーチ状況", ""),
        }
        for ci in unmatched_csv
    ],
}

output = BASE / "data" / "cross-reference-results.json"
with open(output, "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)
print(f"\nSaved to {output}")
