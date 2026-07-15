#!/usr/bin/env python3
"""
Fetch OGP images from gym websites as fallback for gyms without Google photos.
Also attempts to find hero/climbing images from the page if no OGP image.
Targets 8 priority prefectures.
"""

import json
import re
import time
import sys
import urllib.request
import urllib.error
from html.parser import HTMLParser
from pathlib import Path

BASE = Path("/Users/ryuichi/Desktop/cc-company")
GYMS_FILE = BASE / "data" / "gyms-verified.json"
REPORT_FILE = BASE / "data" / "ogp-fetch-report.json"

PRIORITY_PREFS = ["東京都", "千葉県", "茨城県", "栃木県", "埼玉県", "神奈川県", "静岡県", "群馬県"]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "ja,en;q=0.9",
}


class MetaParser(HTMLParser):
    """Extract OGP image and other useful meta/img tags."""

    def __init__(self):
        super().__init__()
        self.ogp_image = None
        self.twitter_image = None
        self.favicon = None
        self.hero_images = []  # large images from <img> tags
        self._in_body = False
        self._img_count = 0

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)

        if tag == "meta":
            prop = d.get("property", "") or d.get("name", "")
            content = d.get("content", "")
            if prop == "og:image" and content:
                self.ogp_image = content
            elif prop == "twitter:image" and content:
                self.twitter_image = content

        elif tag == "body":
            self._in_body = True

        elif tag == "img" and self._in_body and self._img_count < 20:
            self._img_count += 1
            src = d.get("src", "")
            if not src:
                src = d.get("data-src", "") or d.get("data-lazy-src", "")
            if src and not src.endswith(".svg") and not "logo" in src.lower():
                # Check for size hints
                width = d.get("width", "")
                height = d.get("height", "")
                alt = d.get("alt", "").lower()
                cls = d.get("class", "").lower()

                # Prioritize hero-like images
                is_hero = any(kw in cls for kw in ["hero", "main", "banner", "visual", "mv", "keyvisual", "top"])
                is_large = (width.isdigit() and int(width) >= 400) or "100%" in (d.get("style", ""))

                if is_hero or is_large or len(self.hero_images) < 5:
                    self.hero_images.append({
                        "src": src,
                        "alt": d.get("alt", ""),
                        "is_hero": is_hero,
                        "is_large": is_large,
                    })


def fetch_page(url: str, timeout: int = 10) -> "str | None":
    """Fetch HTML content from URL."""
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            # Only read first 200KB to avoid large pages
            content = resp.read(200_000)
            charset = resp.headers.get_content_charset() or "utf-8"
            return content.decode(charset, errors="replace")
    except (urllib.error.URLError, urllib.error.HTTPError, Exception) as e:
        return None


def resolve_url(base_url: str, img_url: str) -> str:
    """Resolve relative URL to absolute."""
    if img_url.startswith("http"):
        return img_url
    if img_url.startswith("//"):
        return "https:" + img_url
    if img_url.startswith("/"):
        # Extract domain
        from urllib.parse import urlparse
        parsed = urlparse(base_url)
        return f"{parsed.scheme}://{parsed.netloc}{img_url}"
    # Relative path
    if base_url.endswith("/"):
        return base_url + img_url
    return base_url.rsplit("/", 1)[0] + "/" + img_url


def main():
    with open(GYMS_FILE) as f:
        gyms = json.load(f)

    # Find gyms in priority prefs that have website but no photos
    targets = []
    for i, g in enumerate(gyms):
        if g.get("prefecture_name") not in PRIORITY_PREFS:
            continue
        has_photos = (g.get("photos") and len(g["photos"]) > 0) or g.get("photo_url")
        if not has_photos and g.get("website"):
            targets.append((i, g))

    print(f"Gyms needing OGP/web image: {len(targets)}", flush=True)

    stats = {"ogp_found": 0, "twitter_found": 0, "hero_found": 0, "no_image": 0, "fetch_failed": 0}
    no_image_gyms = []

    for idx, (i, gym) in enumerate(targets):
        name = gym["name"]
        website = gym["website"]

        html = fetch_page(website)
        if not html:
            stats["fetch_failed"] += 1
            no_image_gyms.append({"name": name, "website": website, "reason": "fetch_failed"})
            time.sleep(0.3)
            if (idx + 1) % 20 == 0:
                print(f"Progress: {idx + 1}/{len(targets)}", flush=True)
            continue

        parser = MetaParser()
        try:
            parser.feed(html)
        except Exception:
            pass

        image_url = None
        source_type = None

        if parser.ogp_image:
            image_url = resolve_url(website, parser.ogp_image)
            source_type = "ogp"
            stats["ogp_found"] += 1
        elif parser.twitter_image:
            image_url = resolve_url(website, parser.twitter_image)
            source_type = "twitter_card"
            stats["twitter_found"] += 1
        else:
            # Try hero images
            hero = None
            for img in parser.hero_images:
                if img["is_hero"]:
                    hero = img
                    break
            if not hero and parser.hero_images:
                hero = parser.hero_images[0]

            if hero:
                image_url = resolve_url(website, hero["src"])
                source_type = "hero_image"
                stats["hero_found"] += 1

        if image_url:
            photo_entry = {
                "url": image_url,
                "attribution": {
                    "name": name,
                    "uri": website,
                    "source": f"公式サイト ({source_type})",
                },
            }
            if not gyms[i].get("photos"):
                gyms[i]["photos"] = []
            gyms[i]["photos"].insert(0, photo_entry)
            gyms[i]["photo_url"] = image_url
        else:
            stats["no_image"] += 1
            no_image_gyms.append({"name": name, "website": website, "reason": "no_image_found"})

        if (idx + 1) % 20 == 0 or (idx + 1) == len(targets):
            print(f"Progress: {idx + 1}/{len(targets)} — OGP: {stats['ogp_found']}, "
                  f"hero: {stats['hero_found']}, none: {stats['no_image']}, fail: {stats['fetch_failed']}",
                  flush=True)

        time.sleep(0.3)

    # Save
    with open(GYMS_FILE, "w", encoding="utf-8") as f:
        json.dump(gyms, f, ensure_ascii=False, indent=2)
        f.write("\n")

    report = {"stats": stats, "no_image_gyms": no_image_gyms}
    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print(f"\n=== SUMMARY ===")
    for k, v in stats.items():
        print(f"  {k}: {v}")
    if no_image_gyms:
        print(f"\nStill no image ({len(no_image_gyms)}):")
        for g in no_image_gyms:
            print(f"  - {g['name']} ({g['reason']})")


if __name__ == "__main__":
    main()
