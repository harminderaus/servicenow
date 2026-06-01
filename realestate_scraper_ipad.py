"""
realestate.com.au scraper — iPad compatible version
Houses for sale in North Sydney, NSW

Compatible with:
  - Pythonista 3  (App Store)
  - a-Shell       (App Store)
  - Carnets       (App Store)

Only standard / pure-Python packages required:
  pip install requests beautifulsoup4
  (both are pre-installed in Pythonista)

Usage:
  Run this file in Pythonista, a-Shell, or any Python 3.8+ environment.
  Results are saved to north_sydney_listings.json and north_sydney_listings.csv
  in the same directory as this script.
"""

import json
import csv
import time
import sys
import logging
from datetime import datetime
from typing import Any
from pathlib import Path

try:
    import requests
except ImportError:
    sys.exit("Install requests first:  pip install requests")

try:
    from bs4 import BeautifulSoup
except ImportError:
    sys.exit("Install beautifulsoup4 first:  pip install beautifulsoup4")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

BASE_URL   = "https://www.realestate.com.au"
SEARCH_URL = (
    "https://www.realestate.com.au"
    "/buy/property-house-in-north+sydney%2c+nsw/list-{page}"
)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (iPad; CPU OS 17_4 like Mac OS X) "
        "AppleWebKit/605.1.15 (KHTML, like Gecko) "
        "Version/17.4 Mobile/15E148 Safari/604.1"
    ),
    "Accept":          "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-AU,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection":      "keep-alive",
}

# Output directory — same folder as this script
OUT_DIR = Path(__file__).parent


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_session() -> requests.Session:
    s = requests.Session()
    s.headers.update(HEADERS)
    return s


def fetch_page(session: requests.Session, url: str, retries: int = 3) -> str | None:
    for attempt in range(1, retries + 1):
        try:
            r = session.get(url, timeout=30)
            if r.status_code == 200:
                return r.text
            if r.status_code == 404:
                log.warning("404 at %s", url)
                return None
            log.warning("HTTP %s (attempt %d) — %s", r.status_code, attempt, url)
        except Exception as exc:
            log.warning("Attempt %d failed: %s", attempt, exc)
        time.sleep(2 ** attempt)
    return None


def extract_next_data(html: str) -> dict | None:
    """Pull the __NEXT_DATA__ JSON blob embedded in the page."""
    soup = BeautifulSoup(html, "html.parser")  # built-in parser, no lxml needed
    tag  = soup.find("script", {"id": "__NEXT_DATA__"})
    if tag and tag.string:
        try:
            return json.loads(tag.string)
        except json.JSONDecodeError as exc:
            log.error("JSON parse error: %s", exc)
    return None


def _get(d: Any, *keys, default=None):
    """Safely traverse nested dicts/lists."""
    for k in keys:
        if d is None:
            return default
        if isinstance(d, dict):
            d = d.get(k)
        elif isinstance(d, list) and isinstance(k, int):
            d = d[k] if k < len(d) else None
        else:
            return default
    return d if d is not None else default


def _find_listings(data: dict) -> list | None:
    candidates = [
        _get(data, "props", "pageProps", "searchResults", "results"),
        _get(data, "props", "pageProps", "results"),
        _get(data, "props", "pageProps", "listings"),
        _get(data, "props", "pageProps", "data", "results"),
        _get(data, "props", "pageProps", "data", "listings"),
        _get(data, "props", "pageProps", "initialState", "search", "results"),
    ]
    return next((c for c in candidates if isinstance(c, list) and c), None)


def _total_pages(data: dict) -> int:
    pagination = (
        _get(data, "props", "pageProps", "searchResults", "pagination")
        or _get(data, "props", "pageProps", "pagination")
        or {}
    )
    if _get(pagination, "totalPages"):
        return int(_get(pagination, "totalPages"))
    total = int(
        _get(data, "props", "pageProps", "searchResults", "totalResults")
        or _get(data, "props", "pageProps", "totalResults")
        or 0
    )
    return max(1, -(-total // 25))


# ---------------------------------------------------------------------------
# Listing parsing
# ---------------------------------------------------------------------------

def parse_listing(listing: dict) -> dict:
    prop    = _get(listing, "property", default={})
    addr    = _get(prop, "address", default={})
    price   = _get(listing, "price", default={})
    general = _get(prop, "features", "general", default={})
    media   = _get(prop, "media", default={})
    lister  = _get(listing, "lister", default={})

    street  = " ".join(filter(None, [
        _get(addr, "streetNumber", default=""),
        _get(addr, "street", default=""),
    ]))
    suburb   = _get(addr, "suburb", default="")
    state    = _get(addr, "state", default="")
    postcode = _get(addr, "postcode", default="")
    full_addr = ", ".join(filter(None, [street, suburb, state, postcode]))

    display_price = (
        _get(price, "display", default="")
        or _get(listing, "priceLabel", default="")
    )

    slug = _get(listing, "prettyUrl", default="")
    url  = f"{BASE_URL}{slug}" if str(slug).startswith("/") else str(slug)

    images = _get(media, "images", default=[])
    hero   = _get(images, 0, "server", default="") if images else ""

    agents = ", ".join(
        a.get("name", "") for a in _get(listing, "agents", default=[]) if a.get("name")
    )

    land_size = _get(general, "landSize", default="")
    land_unit = _get(general, "landSizeUnit", default="")

    return {
        "listing_id":    _get(listing, "listingId", default=""),
        "address":       full_addr,
        "suburb":        suburb,
        "state":         state,
        "postcode":      postcode,
        "price":         display_price,
        "property_type": _get(prop, "propertyType", "display", default=""),
        "bedrooms":      _get(general, "bedrooms", default=""),
        "bathrooms":     _get(general, "bathrooms", default=""),
        "car_spaces":    _get(general, "carSpaces", default=""),
        "land_size":     f"{land_size} {land_unit}".strip() if land_size else "",
        "agency":        _get(lister, "name", default=""),
        "agents":        agents,
        "url":           url,
        "hero_image":    hero,
    }


def extract_listings(data: dict) -> list[dict]:
    raw = _find_listings(data)
    if raw is None:
        log.warning("Could not find listings in page data")
        return []
    out = []
    for item in raw:
        listing = item.get("listing", item)
        try:
            row = parse_listing(listing)
            if row["listing_id"] or row["address"]:
                out.append(row)
        except Exception as exc:
            log.debug("Skipped item: %s", exc)
    return out


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------

def save_json(listings: list[dict]) -> str:
    path = OUT_DIR / "north_sydney_listings.json"
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(
            {
                "scraped_at": datetime.now().isoformat(),
                "suburb":     "North Sydney, NSW",
                "count":      len(listings),
                "listings":   listings,
            },
            fh, indent=2, ensure_ascii=False,
        )
    log.info("Saved JSON → %s", path)
    return str(path)


def save_csv(listings: list[dict]) -> str:
    if not listings:
        return ""
    path = OUT_DIR / "north_sydney_listings.csv"
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(listings[0].keys()))
        w.writeheader()
        w.writerows(listings)
    log.info("Saved CSV  → %s", path)
    return str(path)


def print_summary(listings: list[dict]) -> None:
    print("\n" + "=" * 80)
    print(f"  North Sydney, NSW — Houses for Sale  ({len(listings)} listings)")
    print("=" * 80)
    print(f"  {'Address':<42} {'Price':<20} {'Bed':>3} {'Bath':>4}")
    print("  " + "-" * 74)
    for r in listings[:30]:
        print(
            f"  {r['address'][:42]:<42} "
            f"{r['price'][:20]:<20} "
            f"{str(r['bedrooms']):>3} "
            f"{str(r['bathrooms']):>4}"
        )
    if len(listings) > 30:
        print(f"  ... and {len(listings) - 30} more")
    print("=" * 80)
    print(f"  Full results saved to: {OUT_DIR}")


# ---------------------------------------------------------------------------
# Scrape loop
# ---------------------------------------------------------------------------

def scrape() -> list[dict]:
    session      = make_session()
    all_listings: list[dict] = []
    seen_ids:    set         = set()

    log.info("Starting — North Sydney, NSW houses for sale")

    url_p1 = SEARCH_URL.format(page=1)
    log.info("Fetching page 1...")
    html = fetch_page(session, url_p1)
    if not html:
        log.error("Could not fetch page 1")
        return all_listings

    data = extract_next_data(html)
    if not data:
        log.error(
            "Page loaded but no listing data found.\n"
            "  The site may have changed its structure — save the HTML and inspect it."
        )
        return all_listings

    total_pages = _total_pages(data)
    log.info("Total pages: %d", total_pages)

    for row in extract_listings(data):
        if row["listing_id"] not in seen_ids:
            seen_ids.add(row["listing_id"])
            all_listings.append(row)
    log.info("Page 1 → %d listings (running total: %d)", len(all_listings), len(all_listings))

    for page in range(2, total_pages + 1):
        url = SEARCH_URL.format(page=page)
        log.info("Fetching page %d / %d ...", page, total_pages)
        html = fetch_page(session, url)
        if not html:
            break

        data = extract_next_data(html)
        if not data:
            break

        before = len(all_listings)
        for row in extract_listings(data):
            if row["listing_id"] not in seen_ids:
                seen_ids.add(row["listing_id"])
                all_listings.append(row)
        added = len(all_listings) - before

        log.info("Page %d → %d new  (running total: %d)", page, added, len(all_listings))
        if added == 0:
            log.info("No new listings — stopping early")
            break

        time.sleep(1.5)

    log.info("Scrape complete — %d unique listings", len(all_listings))
    return all_listings


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    listings = scrape()

    if not listings:
        print("\nNo listings collected.")
        print("Make sure you are on a Wi-Fi or cellular connection (not a VPN/proxy).")
        sys.exit(1)

    save_json(listings)
    save_csv(listings)
    print_summary(listings)
