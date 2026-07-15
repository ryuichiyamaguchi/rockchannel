#!/usr/bin/env python3
"""
Merge Instagram accounts and company names from cross-reference-results.json
into gyms-verified.json for the 58 matched gyms.
"""

import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

def main():
    # Load data
    with open(DATA_DIR / "cross-reference-results.json", "r", encoding="utf-8") as f:
        xref = json.load(f)

    with open(DATA_DIR / "gyms-verified.json", "r", encoding="utf-8") as f:
        gyms = json.load(f)

    matched = xref["matched"]

    # Counters
    instagram_added = 0
    company_added = 0
    website_updated = 0
    total_matched = len(matched)

    for m in matched:
        idx = m["existing_idx"]
        gym = gyms[idx]

        # Mark as cross-referenced
        gym["csv_verified"] = True

        # Instagram
        ig = m.get("csv_instagram", "").strip()
        if ig:
            gym["instagram"] = ig
            instagram_added += 1

        # Company
        co = m.get("csv_company", "").strip()
        if co:
            gym["company"] = co
            company_added += 1

        # Website: update only if existing is missing/None
        existing_website = (gym.get("website") or "").strip()
        csv_website = m.get("csv_website", "").strip()
        if (not existing_website or existing_website == "None") and csv_website:
            gym["website"] = csv_website
            website_updated += 1

    # Save updated gyms
    with open(DATA_DIR / "gyms-verified.json", "w", encoding="utf-8") as f:
        json.dump(gyms, f, ensure_ascii=False, indent=2)
        f.write("\n")

    # Save report
    report = {
        "instagram_added": instagram_added,
        "company_added": company_added,
        "website_updated": website_updated,
        "total_matched": total_matched,
    }
    with open(DATA_DIR / "merge-report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print("Merge complete:")
    for k, v in report.items():
        print(f"  {k}: {v}")

if __name__ == "__main__":
    main()
