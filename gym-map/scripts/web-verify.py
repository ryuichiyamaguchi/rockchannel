#!/usr/bin/env python3
"""
Web verification script for existing_only gyms.
Checks websites to determine if each entry is a real climbing gym.
"""

import asyncio
import aiohttp
import json
import ssl
import re
import sys
from pathlib import Path
from datetime import datetime

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
INPUT_FILE = DATA_DIR / "cross-reference-results.json"
OUTPUT_FILE = DATA_DIR / "web-verify-results.json"

CONCURRENCY = 20
TIMEOUT = 10

USER_AGENT = "Mozilla/5.0 (compatible; RockChannel Bot)"

# Climbing-related keywords
CLIMBING_JP = ["クライミング", "ボルダリング", "壁", "ウォール", "ルート", "課題", "グレード", "ホールド"]
CLIMBING_EN = ["climbing", "bouldering", "wall", "route"]

# Strong climbing indicators (in name or content)
STRONG_CLIMBING = ["クライミング", "ボルダリング", "climbing", "bouldering"]

# Non-climbing indicators
NON_CLIMBING = ["スポーツクラブ", "フィットネス", "整体", "公園", "研究所", "リソール", "協会"]


def has_climbing_keywords(text: str) -> bool:
    """Check if text contains climbing-related keywords."""
    lower = text.lower()
    for kw in CLIMBING_JP:
        if kw in text:
            return True
    for kw in CLIMBING_EN:
        if kw in lower:
            return True
    return False


def has_strong_climbing_keywords(text: str) -> bool:
    """Check for strong climbing indicators."""
    lower = text.lower()
    for kw in STRONG_CLIMBING:
        if kw in text or kw in lower:
            return True
    return False


def has_non_climbing_keywords(text: str) -> bool:
    """Check for non-climbing indicators."""
    for kw in NON_CLIMBING:
        if kw in text:
            return True
    return False


async def check_website(session: aiohttp.ClientSession, gym: dict) -> dict:
    """Check a single gym's website and classify it."""
    result = {**gym, "status": None, "http_code": None, "classification": None, "reason": ""}

    website = gym.get("website")
    name = gym.get("name", "")

    name_has_climbing = has_strong_climbing_keywords(name)
    name_has_non_climbing = has_non_climbing_keywords(name)

    if not website or website.strip() == "" or website == "None":
        # No website — classify by name
        if name_has_climbing:
            result["classification"] = "likely_climbing"
            result["reason"] = "No website; name contains climbing keywords"
        else:
            result["classification"] = "uncertain"
            result["reason"] = "No website; name ambiguous"
        return result

    # Try fetching the website
    try:
        # Create a permissive SSL context for old certs
        ssl_ctx = ssl.create_default_context()
        ssl_ctx.check_hostname = False
        ssl_ctx.verify_mode = ssl.CERT_NONE

        async with session.get(
            website.strip(),
            timeout=aiohttp.ClientTimeout(total=TIMEOUT),
            ssl=ssl_ctx,
            allow_redirects=True,
        ) as resp:
            result["http_code"] = resp.status

            if resp.status == 200:
                result["status"] = "alive"
                try:
                    content = await resp.text(errors="replace")
                except Exception:
                    content = ""

                combined = name + " " + content
                page_climbing = has_climbing_keywords(content)
                page_non_climbing = has_non_climbing_keywords(name)

                if page_climbing:
                    if name_has_non_climbing and not name_has_climbing:
                        result["classification"] = "not_climbing"
                        result["reason"] = "Non-climbing facility name despite some climbing content"
                    else:
                        result["classification"] = "verified_climbing"
                        result["reason"] = "Website alive + climbing keywords found"
                else:
                    if name_has_climbing:
                        result["classification"] = "likely_climbing"
                        result["reason"] = "Website alive but no keywords; name has climbing terms"
                    elif name_has_non_climbing:
                        result["classification"] = "not_climbing"
                        result["reason"] = "No climbing keywords + non-climbing name"
                    else:
                        result["classification"] = "uncertain"
                        result["reason"] = "Website alive but no climbing keywords; name ambiguous"
            else:
                # Non-200 status
                result["status"] = "error"
                if name_has_climbing:
                    result["classification"] = "likely_climbing"
                    result["reason"] = f"HTTP {resp.status}; name contains climbing keywords"
                elif name_has_non_climbing:
                    result["classification"] = "not_climbing"
                    result["reason"] = f"HTTP {resp.status}; non-climbing name"
                else:
                    result["classification"] = "uncertain"
                    result["reason"] = f"HTTP {resp.status}; ambiguous name"

    except asyncio.TimeoutError:
        result["status"] = "timeout"
        if name_has_climbing:
            result["classification"] = "likely_climbing"
            result["reason"] = "Timeout; name contains climbing keywords"
        else:
            result["classification"] = "uncertain"
            result["reason"] = "Timeout; ambiguous name"
    except Exception as e:
        err_type = type(e).__name__
        result["status"] = f"error:{err_type}"
        if name_has_climbing:
            result["classification"] = "likely_climbing"
            result["reason"] = f"{err_type}; name contains climbing keywords"
        elif name_has_non_climbing:
            result["classification"] = "not_climbing"
            result["reason"] = f"{err_type}; non-climbing name"
        else:
            result["classification"] = "uncertain"
            result["reason"] = f"{err_type}; ambiguous name"

    return result


async def main():
    print(f"[{datetime.now():%H:%M:%S}] Loading data from {INPUT_FILE}")
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    gyms = data["existing_only"]
    total = len(gyms)
    print(f"[{datetime.now():%H:%M:%S}] Found {total} gyms to verify")

    results = []
    semaphore = asyncio.Semaphore(CONCURRENCY)

    async def bounded_check(session, gym, idx):
        async with semaphore:
            r = await check_website(session, gym)
            return r

    connector = aiohttp.TCPConnector(limit=CONCURRENCY, force_close=True)
    headers = {"User-Agent": USER_AGENT}

    async with aiohttp.ClientSession(connector=connector, headers=headers) as session:
        tasks = []
        for i, gym in enumerate(gyms):
            tasks.append(bounded_check(session, gym, i))

        done = 0
        for coro in asyncio.as_completed(tasks):
            r = await coro
            results.append(r)
            done += 1
            if done % 20 == 0 or done == total:
                print(f"[{datetime.now():%H:%M:%S}] Progress: {done}/{total}")

    # Classify into buckets
    buckets = {
        "verified_climbing": [],
        "likely_climbing": [],
        "not_climbing": [],
        "uncertain": [],
    }

    for r in results:
        cls = r["classification"]
        buckets[cls].append(r)

    # Sort each bucket by idx
    for k in buckets:
        buckets[k].sort(key=lambda x: x["idx"])

    summary = {k: len(v) for k, v in buckets.items()}
    summary["total"] = total

    output = {**buckets, "summary": summary}

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"\n=== RESULTS ===")
    for k, v in summary.items():
        print(f"  {k}: {v}")
    print(f"\nSaved to {OUTPUT_FILE}")


if __name__ == "__main__":
    asyncio.run(main())
