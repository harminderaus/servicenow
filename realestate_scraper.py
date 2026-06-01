"""
Scraper for realestate.com.au — houses for sale in North Sydney, NSW.

Extracts listing data from the __NEXT_DATA__ JSON blob embedded in each
search-results page and saves results to:
  - north_sydney_listings.json
  - north_sydney_listings.csv

Usage:
    python3 realestate_scraper.py
    python3 realestate_scraper.py --proxy http://user:pass@host:port
    python3 realestate_scraper.py --max-pages 3
    python3 realestate_scraper.py --debug    # dump raw HTML for inspection

Requirements:
    pip install curl_cffi beautifulsoup4 lxml

Note on cloud environments:
    realestate.com.au blocks all datacenter / cloud IP ranges at the CDN level.
    If you see "Host not in allowlist" errors run this script from a residential
    internet connection or supply a residential proxy via --proxy.
"""

import argparse
import json
import csv
import time
import sys
import logging
from datetime import datetime
from typing import Any

from curl_cffi import requests as cr
from bs4 import BeautifulSoup

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

BASE_URL  = "https://www.realestate.com.au"
SEARCH_URL = (
    "https://www.realestate.com.au"
    "/buy/property-house-in-north+sydney%2c+nsw/list-{page}"
)


# ---------------------------------------------------------------------------
# HTTP helpers
# ---------------------------------------------------------------------------

def make_session(proxy: str | None = None) -> cr.Session:
    session = cr.Session(impersonate="chrome124")
    session.headers.update({
        "Accept":          "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "en-AU,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "Sec-Fetch-Dest":  "document",
        "Sec-Fetch-Mode":  "navigate",
        "Sec-Fetch-Site":  "none",
        "Sec-Fetch-User":  "?1",
        "Upgrade-Insecure-Requests": "1",
    })
    if proxy:
        session.proxies = {"http": proxy, "https": proxy}
    return session


def fetch_page(session: cr.Session, url: str, retries: int = 3, debug: bool = False) -> str | None:
    """Fetch URL with exponential-backoff retries. Returns HTML text or None."""
    for attempt in range(1, retries + 1):
        try:
            resp = session.get(url, timeout=30)
            if resp.status_code == 200:
                if debug:
                    fname = f"debug_page_{url.split('list-')[-1]}.html"
                    with open(fname, "w", encoding="utf-8") as fh:
                        fh.write(resp.text)
                    log.info("Debug HTML saved → %s", fname)
                return resp.text
            if resp.status_code == 404:
                log.warning("404 at %s — assuming no more pages", url)
                return None
            if resp.status_code == 403:
                log.error(
                    "HTTP 403 (attempt %d): %s\n"
                    "  → realestate.com.au blocks datacenter IPs.\n"
                    "  → Run from a residential connection or pass --proxy.",
                    attempt, resp.text[:120],
                )
            else:
                log.warning("HTTP %s for %s (attempt %d)", resp.status_code, url, attempt)
        except Exception as exc:
            log.warning("Request error attempt %d: %s", attempt, exc)
        time.sleep(2 ** attempt)
    return None


# ---------------------------------------------------------------------------
# __NEXT_DATA__ parsing
# ---------------------------------------------------------------------------

def extract_next_data(html: str) -> dict | None:
    soup = BeautifulSoup(html, "lxml")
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


def _find_listings_array(data: dict) -> list | None:
    """Try several known paths in the __NEXT_DATA__ tree."""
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
    page = (
        _get(data, "props", "pageProps", "searchResults", "pagination")
        or _get(data, "props", "pageProps", "pagination")
        or {}
    )
    if _get(page, "totalPages"):
        return int(_get(page, "totalPages"))
    total = int(
        _get(data, "props", "pageProps", "searchResults", "totalResults")
        or _get(data, "props", "pageProps", "totalResults")
        or 0
    )
    return max(1, -(-total // 25))  # ceiling division, 25 per page


# ---------------------------------------------------------------------------
# Listing extraction
# ---------------------------------------------------------------------------

def parse_listing(listing: dict) -> dict:
    """Flatten one raw listing dict into a clean output row."""
    prop     = _get(listing, "property", default={})
    addr     = _get(prop, "address", default={})
    price    = _get(listing, "price", default={})
    features = _get(prop, "features", default={})
    general  = _get(features, "general", default={})
    media    = _get(prop, "media", default={})
    lister   = _get(listing, "lister", default={})

    street_num  = _get(addr, "streetNumber", default="")
    street_name = _get(addr, "street", default="")
    suburb      = _get(addr, "suburb", default="")
    state       = _get(addr, "state", default="")
    postcode    = _get(addr, "postcode", default="")
    full_addr   = " ".join(filter(None, [
        f"{street_num} {street_name}".strip(),
        suburb, state, postcode,
    ]))

    display_price = (
        _get(price, "display", default="")
        or _get(listing, "priceLabel", default="")
        or _get(listing, "price", "display", default="")
    )

    slug = _get(listing, "prettyUrl", default="")
    url  = f"{BASE_URL}{slug}" if slug.startswith("/") else slug

    images    = _get(media, "images", default=[])
    hero      = _get(images, 0, "server", default="") if images else ""

    agents    = ", ".join(
        a.get("name", "") for a in _get(listing, "agents", default=[]) if a.get("name")
    )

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
        "land_size":     (
            f"{_get(general, 'landSize', default='')} "
            f"{_get(general, 'landSizeUnit', default='')}".strip()
        ),
        "agency":        _get(lister, "name", default=""),
        "agents":        agents,
        "url":           url,
        "hero_image":    hero,
    }


def extract_listings(data: dict) -> list[dict]:
    raw = _find_listings_array(data)
    if raw is None:
        log.warning("Could not locate listings array in __NEXT_DATA__")
        return []
    results = []
    for item in raw:
        listing = item.get("listing", item)
        try:
            row = parse_listing(listing)
            if row["listing_id"] or row["address"]:
                results.append(row)
        except Exception as exc:
            log.debug("Skipped malformed listing: %s", exc)
    return results


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------

def save_json(listings: list[dict], path: str) -> None:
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
    log.info("Saved %d listings → %s", len(listings), path)


def save_csv(listings: list[dict], path: str) -> None:
    if not listings:
        return
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(listings[0].keys()))
        w.writeheader()
        w.writerows(listings)
    log.info("Saved %d listings → %s", len(listings), path)


def print_summary(listings: list[dict]) -> None:
    print("\n" + "=" * 88)
    print(f"  North Sydney, NSW — Houses for Sale   ({len(listings)} listings found)")
    print("=" * 88)
    print(f"  {'Address':<46} {'Price':<20} {'Bed':>3} {'Bath':>4} {'Car':>3}")
    print("  " + "-" * 84)
    for r in listings[:30]:
        print(
            f"  {r['address'][:46]:<46} "
            f"{r['price'][:20]:<20} "
            f"{str(r['bedrooms']):>3} "
            f"{str(r['bathrooms']):>4} "
            f"{str(r['car_spaces']):>3}"
        )
    if len(listings) > 30:
        print(f"  ... and {len(listings) - 30} more  (full list in north_sydney_listings.csv)")
    print("=" * 88)


# ---------------------------------------------------------------------------
# Main scrape loop
# ---------------------------------------------------------------------------

def scrape(proxy: str | None, max_pages: int | None, debug: bool) -> list[dict]:
    session      = make_session(proxy)
    all_listings: list[dict] = []
    seen_ids:    set[str]   = set()

    log.info("Scraping: houses for sale in North Sydney, NSW")
    if proxy:
        log.info("Using proxy: %s", proxy)

    # ---- page 1 (also reveals total page count) ----------------------------
    url_p1 = SEARCH_URL.format(page=1)
    log.info("Fetching page 1 → %s", url_p1)
    html = fetch_page(session, url_p1, debug=debug)
    if not html:
        return all_listings

    data = extract_next_data(html)
    if not data:
        log.error(
            "No __NEXT_DATA__ JSON found in page 1 HTML.\n"
            "  Run with --debug to save the raw HTML for inspection."
        )
        if debug:
            with open("debug_raw_page1.html", "w") as fh:
                fh.write(html)
        return all_listings

    total_pages = _total_pages(data)
    if max_pages:
        total_pages = min(total_pages, max_pages)
    log.info("Total pages to scrape: %d", total_pages)

    listings = extract_listings(data)
    log.info("Page 1 → %d listings", len(listings))
    for row in listings:
        if row["listing_id"] not in seen_ids:
            seen_ids.add(row["listing_id"])
            all_listings.append(row)

    # ---- pages 2+ ----------------------------------------------------------
    for page in range(2, total_pages + 1):
        url = SEARCH_URL.format(page=page)
        log.info("Fetching page %d/%d → %s", page, total_pages, url)
        html = fetch_page(session, url, debug=debug)
        if not html:
            log.warning("No HTML for page %d — stopping", page)
            break

        data = extract_next_data(html)
        if not data:
            log.warning("No __NEXT_DATA__ on page %d — stopping", page)
            break

        listings = extract_listings(data)
        log.info("Page %d → %d listings", page, len(listings))
        if not listings:
            log.info("Empty page — all listings collected")
            break

        for row in listings:
            if row["listing_id"] not in seen_ids:
                seen_ids.add(row["listing_id"])
                all_listings.append(row)

        time.sleep(1.5)  # polite crawl delay

    log.info("Done — %d unique listings collected", len(all_listings))
    return all_listings


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Scrape houses for sale in North Sydney from realestate.com.au"
    )
    p.add_argument(
        "--proxy",
        metavar="URL",
        default=None,
        help="HTTP/HTTPS proxy (e.g. http://user:pass@host:port). "
             "Required when running from a cloud/datacenter environment.",
    )
    p.add_argument(
        "--max-pages",
        metavar="N",
        type=int,
        default=None,
        help="Limit scrape to N pages (default: all pages).",
    )
    p.add_argument(
        "--debug",
        action="store_true",
        help="Save raw HTML pages to disk for inspection.",
    )
    p.add_argument(
        "--output-json",
        metavar="FILE",
        default="north_sydney_listings.json",
        help="Output JSON file (default: north_sydney_listings.json).",
    )
    p.add_argument(
        "--output-csv",
        metavar="FILE",
        default="north_sydney_listings.csv",
        help="Output CSV file (default: north_sydney_listings.csv).",
    )
    return p.parse_args()


if __name__ == "__main__":
    args = parse_args()
    listings = scrape(
        proxy=args.proxy,
        max_pages=args.max_pages,
        debug=args.debug,
    )

    if not listings:
        log.warning(
            "No listings collected.\n"
            "  If you see 403 errors, the site is blocking datacenter IPs.\n"
            "  Solutions:\n"
            "    1. Run locally from a residential internet connection.\n"
            "    2. Pass a residential proxy: --proxy http://user:pass@host:port\n"
            "    3. Use a VPN with a residential exit node."
        )
        sys.exit(1)

    save_json(listings, args.output_json)
    save_csv(listings, args.output_csv)
    print_summary(listings)
