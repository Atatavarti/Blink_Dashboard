"""
Blink Pricing Scraper v7 — Final
Lessons learned from v1-v6:
  - site: operator ignored by Serper shopping endpoint
  - One generic query returns mixed retailers — add retailer name to bias results
  - token_set_ratio can match wrong SKU within segment — need keyword anchors
  - Lowest price alone not enough — segment + keywords + price range all required
  - Multipack results (2-cam, 3-pack etc) contaminate single-unit prices
  - blink_final.csv prices are stale — scrape Amazon live like all other retailers

Flow:
  1. Query each retailer once: "Blink camera <RetailerName>" — 6 retailers incl Amazon
  2. Filter results to that retailer + Blink products only
  3. Per SKU: segment filter → multipack filter → keyword anchors → WRatio → price range
  4. Recompute price_vs_amazon using live scraped Amazon price (not stale CSV)

Run: python blink_pricing_scraper_v7.py
Out: ~/Desktop/Blink_Dashboard/data/blink_pricing.csv
"""

import requests
import re
import time
import os
import pandas as pd
from datetime import datetime
from rapidfuzz import fuzz
from bs4 import BeautifulSoup

SERPER_KEY   = "095cbd18f484161d52cd027f1dc27792b9221726"
SCRAPER_KEY  = "530ff4d36e145f09ef0d5e76d94a374e"   # for Amazon + Walmart
OUTPUT_DIR  = os.path.expanduser("~/Desktop/Blink_Dashboard/data")
DATA_DIR    = os.path.expanduser("~/Desktop/Blink_Dashboard/data")

# Serper retailers — Amazon and Walmart excluded (Google Shopping never returns them)
SERPER_RETAILERS = [
    {"name": "Best Buy",   "query": "Blink camera Best Buy"},
    {"name": "Home Depot", "query": "Blink camera Home Depot"},
    {"name": "Lowe's",     "query": "Blink camera Lowes"},
    {"name": "Target",     "query": "Blink camera Target"},
]

# ScraperAPI retailers — direct page scrape, works for Amazon + Walmart
SCRAPER_RETAILERS = [
    {
        "name": "Amazon",
        "url":  "https://www.amazon.com/s?k=Blink+camera&rh=n%3A14248481",
        "type": "amazon",
    },
    {
        "name": "Walmart",
        "url":  "https://www.walmart.com/search?q=Blink+camera",
        "type": "walmart",
    },
]

TARGET_RETAILERS = SERPER_RETAILERS  # used in main loop; SCRAPER_RETAILERS handled separately

# 9 Blink SKUs from blink_final.csv
# must_have: tokens that MUST appear in matched title (distinguishes variants)
# must_not:  tokens that disqualify a match (prevents cross-variant contamination)
# price_floor/ceil: tighter per-SKU range vs generic % of ref_price
BLINK_SKUS = [
    {
        "short_name":  "Blink Outdoor 4 1080p 3 camera",
        "segment":     "Outdoor Camera",
        "amazon_price": 103.99,
        "must_have":   ["outdoor 4"],
        "must_not":    ["2k", "xr", "floodlight", "5 cam", "5-cam", "add-on", "1 camera", "1-camera"],
        "price_floor": 80.0,   # 3-cam system — floor enforces UoM (1-cam is $35-75)
        "price_ceil":  160.0,
    },
    {
        "short_name":  "Blink Video Doorbell",
        "segment":     "Doorbell",
        "amazon_price": 35.99,
        "must_have":   ["doorbell"],
        "must_not":    [],
        "price_floor": 20.0,
        "price_ceil":  80.0,
    },
    {
        "short_name":  "Blink Mini indoor camera 1080p",
        "segment":     "Indoor Camera",
        "amazon_price": 14.99,
        "must_have":   ["mini"],
        "must_not":    ["2k", "pan", "tilt", "outdoor"],
        "price_floor": 10.0,
        "price_ceil":  35.0,
    },
    {
        "short_name":  "Blink Mini 2K indoor camera",
        "segment":     "Indoor Camera",
        "amazon_price": 25.99,
        "must_have":   ["mini", "2k"],
        "must_not":    ["pan", "tilt", "outdoor", "1080"],
        "price_floor": 15.0,
        "price_ceil":  45.0,
    },
    {
        "short_name":  "Blink Outdoor 2K wireless camera",
        "segment":     "Outdoor Camera",
        "amazon_price": 57.99,
        "must_have":   ["outdoor", "2k"],
        "must_not":    ["floodlight", "1080", "xr"],
        "price_floor": 35.0,
        "price_ceil":  90.0,
    },
    {
        "short_name":  "Blink Wired Floodlight Camera",
        "segment":     "Floodlight",
        "amazon_price": 44.99,
        "must_have":   ["wired", "floodlight"],
        "must_not":    ["outdoor 4 floodlight", "battery"],
        "price_floor": 25.0,
        "price_ceil":  75.0,
    },
    {
        "short_name":  "Blink Outdoor 4 Floodlight Camera",
        "segment":     "Floodlight",
        "amazon_price": 54.99,
        "must_have":   ["outdoor", "floodlight"],
        "must_not":    ["wired"],
        "price_floor": 30.0,
        "price_ceil":  90.0,
    },
    {
        "short_name":  "Blink Mini Pan-Tilt Camera",
        "segment":     "Indoor Camera",
        "amazon_price": 39.99,
        "must_have":   ["pan", "tilt"],
        "must_not":    ["outdoor"],
        "price_floor": 20.0,
        "price_ceil":  65.0,
    },
    {
        "short_name":  "Blink Outdoor 4 5 camera system",
        "segment":     "Outdoor Camera",
        "amazon_price": 259.99,
        "must_have":   ["outdoor 4"],
        "must_not":    ["2k", "xr", "floodlight"],
        "price_floor": 170.0,  # 5-cam system — floor enforces UoM (3-cam is $80-160)
        "price_ceil":  400.0,
    },
]

# ── Helpers

def parse_price(p):
    if not p: return None
    m = re.search(r'[\d]+\.?\d*', str(p).replace(',', ''))
    try: return float(m.group()) if m else None
    except: return None

def norm_retailer(source):
    if not source: return None
    s = source.lower()
    if "amazon"     in s: return "Amazon"
    if "best buy"   in s: return "Best Buy"
    if "walmart"    in s: return "Walmart"
    if "home depot" in s: return "Home Depot"
    if "lowe"       in s: return "Lowe's"
    if "target"     in s: return "Target"
    return None

def infer_segment(title):
    t = title.lower()
    if "doorbell"   in t: return "Doorbell"
    if "floodlight" in t: return "Floodlight"
    if "outdoor"    in t: return "Outdoor Camera"
    if "indoor" in t or "mini" in t or "pan" in t or "tilt" in t: return "Indoor Camera"
    return None

# Multipack signals — always reject regardless of SKU
# "2 cameras", "2-pack", "2 cam", "3-pack" etc = wrong UoM
MULTIPACK_SIGNALS = [
    "2 camera", "2-camera", "2 cam", "2-cam", "2-pack", "2 pack",
    "3 camera", "3-camera", "3 cam", "3-cam", "3-pack", "3 pack",
    "4 camera", "4-camera", "4 cam", "4-cam", "4-pack", "4 pack",
    "5 camera", "5-camera", "5 cam", "5-cam", "5-pack", "5 pack",
    "6 camera", "6-camera", "6-pack", "6 pack",
    "2pk", "3pk", "4pk",
]

# Exception: SKUs that ARE multi-camera systems
MULTIPACK_EXCEPTIONS = [
    "Blink Outdoor 4 1080p 3 camera",
    "Blink Outdoor 4 5 camera system",
]

def keyword_match(title, must_have, must_not, sku_name=""):
    t = title.lower()
    if not all(kw in t for kw in must_have):
        return False
    if any(kw in t for kw in must_not):
        return False
    # Block multipacks unless the SKU itself is a multi-camera system
    if sku_name not in MULTIPACK_EXCEPTIONS:
        if any(sig in t for sig in MULTIPACK_SIGNALS):
            return False
    return True

# ── Fetch retailer catalog

def fetch_retailer_catalog(retailer):
    rname = retailer["name"]
    query = retailer["query"]

    r = requests.post(
        "https://google.serper.dev/shopping",
        headers={"X-API-KEY": SERPER_KEY, "Content-Type": "application/json"},
        json={"q": query, "gl": "us", "hl": "en", "num": 20},
        timeout=15,
    )
    r.raise_for_status()
    results = r.json().get("shopping", [])

    # Source distribution for debug
    sources = {}
    for item in results:
        s = norm_retailer(item.get("source","")) or "other"
        sources[s] = sources.get(s, 0) + 1

    # Filter: target retailer + Blink in title
    catalog = []
    for item in results:
        if norm_retailer(item.get("source","")) != rname:
            continue
        title = item.get("title", "")
        if "blink" not in title.lower():
            continue
        price = parse_price(item.get("price"))
        if not price:
            continue
        catalog.append({
            "title":          title,
            "price":          price,
            "original_price": parse_price(item.get("originalPrice")),
            "in_stock":       "out of stock" not in str(item.get("delivery","")).lower(),
            "delivery":       str(item.get("delivery",""))[:60],
            "link":           item.get("link",""),
        })

    return catalog, sources

# ── Match SKU to catalog

def match_sku(sku, catalog):
    """
    Three-stage filtering:
    1. Segment filter  — only look at catalog items in same segment
    2. Keyword filter  — must_have tokens present, must_not absent
    3. WRatio + price  — best fuzzy match within price range
    Returns (matched_item, score) or (None, 0)
    """
    seg       = sku["segment"]
    must_have = sku["must_have"]
    must_not  = sku["must_not"]
    floor     = sku["price_floor"]
    ceil      = sku["price_ceil"]

    # Stage 1: segment
    seg_items = [r for r in catalog if infer_segment(r["title"]) == seg]
    if not seg_items:
        return None, 0, "no_segment"

    # Stage 2: keyword anchors
    kw_items = [r for r in seg_items if keyword_match(r["title"], must_have, must_not, sku["short_name"])]
    if not kw_items:
        return None, 0, "no_keyword"

    # Stage 3: best WRatio within price range
    best_score, best_item = 0, None
    for item in kw_items:
        if not (floor <= item["price"] <= ceil):
            continue
        score = fuzz.WRatio(sku["short_name"], item["title"])
        if score > best_score:
            best_score, best_item = score, item

    if not best_item:
        return None, 0, "price_range"

    return best_item, best_score, "ok"

# ── ScraperAPI fetch functions for Amazon + Walmart

# Blink ASINs from blink_final.csv — one per SKU, exact match
AMAZON_ASINS = [
    {"asin": "B0DHLQT3CG", "short_name": "Blink Outdoor 4 1080p 3 camera"},
    {"asin": "B0DGQZ8JZK", "short_name": "Blink Video Doorbell"},
    {"asin": "B07X27VK3D", "short_name": "Blink Mini indoor camera 1080p"},
    {"asin": "B0F3BB8D37", "short_name": "Blink Mini 2K indoor camera"},
    {"asin": "B0F95XH6ZM", "short_name": "Blink Outdoor 2K wireless camera"},
    {"asin": "B0B5VLCL1N", "short_name": "Blink Wired Floodlight Camera"},
    {"asin": "B0DV4VRMND", "short_name": "Blink Outdoor 4 Floodlight Camera"},
    {"asin": "B09N6D5SDX", "short_name": "Blink Mini Pan-Tilt Camera"},
    {"asin": "B0B1N5FK48", "short_name": "Blink Outdoor 4 5 camera system"},
]

def scrape_amazon_catalog():
    """
    Hit each ASIN product page directly — amazon.com/dp/<ASIN>
    #productTitle and .a-price are rock-solid selectors that never change.
    Far more reliable than search page parsing.
    """
    results = []
    for item in AMAZON_ASINS:
        asin = item["asin"]
        url  = f"https://www.amazon.com/dp/{asin}"
        try:
            resp = requests.get(
                "http://api.scraperapi.com",
                params={"api_key": SCRAPER_KEY, "url": url, "render": "false", "country_code": "us"},
                timeout=45,
            )
            if resp.status_code != 200:
                print(f"  ✗ {asin}: HTTP {resp.status_code}")
                continue

            soup  = BeautifulSoup(resp.text, "html.parser")

            # Title — #productTitle is the most stable Amazon selector
            title_el = soup.select_one("#productTitle")
            if not title_el:
                print(f"  ✗ {asin}: no title found")
                continue
            title = title_el.get_text(separator=" ").strip()

            # Price — try multiple selectors in order of reliability
            price = None
            for sel in [".a-price .a-offscreen", "#priceblock_ourprice",
                        "#priceblock_dealprice", ".a-price-whole"]:
                el = soup.select_one(sel)
                if el:
                    price = parse_price(el.get_text())
                    if price:
                        break

            if not price:
                print(f"  ✗ {asin}: no price found — {title[:40]}")
                continue

            print(f"  ✓ {asin}: ${price:>7} | {title[:55]}")
            results.append({
                "title":          title,
                "price":          price,
                "original_price": None,
                "in_stock":       True,
                "delivery":       "Prime",
                "link":           url,
            })
            time.sleep(0.3)  # light throttle between ASIN requests

        except Exception as e:
            print(f"  ✗ {asin}: {e}")
            continue

    return results


def scrape_walmart_catalog():
    """
    Walmart embeds full product data in __NEXT_DATA__ JSON on every page.
    Use render=false (fast) and parse the JSON blob directly — no JS needed.
    """
    import json, re as _re
    url = "https://www.walmart.com/search?q=Blink+security+camera"
    resp = requests.get(
        "http://api.scraperapi.com",
        params={"api_key": SCRAPER_KEY, "url": url, "render": "false", "country_code": "us"},
        timeout=45,
    )
    if resp.status_code != 200:
        print(f"  ✗ Walmart ScraperAPI failed: {resp.status_code}")
        return []

    results = []

    # Strategy 1: __NEXT_DATA__ JSON blob — most reliable
    nd_match = _re.search(
        r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>',
        resp.text, _re.DOTALL
    )
    if nd_match:
        try:
            data  = json.loads(nd_match.group(1))
            props = data.get("props", {}).get("pageProps", {}).get("initialData", {})
            stacks = props.get("searchResult", {}).get("itemStacks", [])
            items = []
            for stack in stacks:
                items.extend(stack.get("items", []))
            for item in items:
                product = item.get("item", {}).get("product", {})
                name    = product.get("name", "")
                if not name or "blink" not in name.lower():
                    continue
                pi    = product.get("priceInfo", {})
                price = parse_price(
                    str(pi.get("currentPrice", {}).get("price", "")) or
                    str(pi.get("linePrice", ""))
                )
                if not price:
                    continue
                link = "https://www.walmart.com" + product.get("canonicalUrl", "")
                results.append({
                    "title": name, "price": price,
                    "original_price": None, "in_stock": True,
                    "delivery": "", "link": link,
                })
            print(f"  __NEXT_DATA__ found {len(results)} Blink products")
        except Exception as e:
            print(f"  ⚠ __NEXT_DATA__ parse failed: {e}")

    # Strategy 2: regex scan for name+price pairs in any inline JSON
    if not results:
        for m in _re.finditer(
            r'"name"\s*:\s*"([^"]*[Bb]link[^"]*)"[^}]*?"price"\s*:\s*([\d.]+)',
            resp.text
        ):
            name  = m.group(1)
            price = parse_price(m.group(2))
            if name and price and price > 5:
                results.append({
                    "title": name, "price": price,
                    "original_price": None, "in_stock": True,
                    "delivery": "", "link": "",
                })
        print(f"  Regex fallback found {len(results)} Blink products")

    # Deduplicate
    seen, deduped = set(), []
    for r in results:
        key = (r["title"][:40], r["price"])
        if key not in seen:
            seen.add(key)
            deduped.append(r)
    return deduped


def fetch_scraper_retailer(retailer):
    """Route to correct scraper based on retailer type"""
    rname = retailer["name"]
    rtype = retailer["type"]
    sep = chr(10) + chr(9472)*2 + ' ' + rname + ' (ScraperAPI) ' + chr(9472)*2
    print(sep)

    if rtype == "amazon":
        catalog = scrape_amazon_catalog()
    elif rtype == "walmart":
        catalog = scrape_walmart_catalog()
    else:
        return []

    # Filter: Blink only (already done in scrape functions, but double-check)
    catalog = [r for r in catalog if "blink" in r["title"].lower()]
    print(f"Blink catalog at {rname}: {len(catalog)} products")
    for r in catalog[:10]:
        print(f"  ${r['price']:>7} | {r['title'][:65]}")
    return catalog


# ── Main

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # ── Amazon scraped live alongside other retailers (no CSV injection)
    all_rows = []

    # ── Query each retailer
    print(f"\n{'='*65}")
    print(f"QUERYING {len(TARGET_RETAILERS)} RETAILERS")
    print(f"{'='*65}")

    for retailer in TARGET_RETAILERS:
        rname = retailer["name"]
        print(f"\n── {rname} ──")
        print(f"Query: '{retailer['query']}'")

        try:
            catalog, sources = fetch_retailer_catalog(retailer)
        except Exception as e:
            print(f"✗ Error: {e}")
            continue

        print(f"Raw: {sum(sources.values())} results | Sources: {dict(sorted(sources.items(), key=lambda x: -x[1]))}")
        print(f"Blink catalog at {rname}: {len(catalog)} products")
        for r in catalog:
            print(f"  ${r['price']:>7} | {r['title'][:65]}")

        print(f"\nMatching {len(BLINK_SKUS)} SKUs:")
        for sku in BLINK_SKUS:
            item, score, reason = match_sku(sku, catalog)
            ref   = sku["amazon_price"]
            if item:
                delta     = item["price"] - ref
                delta_str = f"+${delta:.2f}" if delta >= 0 else f"-${abs(delta):.2f}"
                print(f"  ✓ [{score:>3}] {sku['short_name']:<40} ${item['price']:>7} ({delta_str}) | {item['title'][:40]}")
                all_rows.append({
                    "sku_query":       sku["short_name"],
                    "segment":         sku["segment"],
                    "retailer":        rname,
                    "title":           item["title"][:80],
                    "price":           item["price"],
                    "original_price":  item.get("original_price"),
                    "ref_price":       ref,
                    "price_vs_amazon": round(item["price"] - ref, 2),
                    "pct_vs_amazon":   round((item["price"] - ref) / ref * 100, 1),
                    "in_stock":        item["in_stock"],
                    "delivery":        item["delivery"],
                    "link":            item["link"],
                    "fuzzy_score":     score,
                    "matched_title":   item["title"][:80],
                    "fail_reason":     "",
                    "scraped_at":      datetime.now().strftime("%Y-%m-%d %H:%M"),
                })
            else:
                print(f"  ✗ [{reason:>12}] {sku['short_name']:<40} not carried / no match")

        time.sleep(0.5)

    # ── ScraperAPI retailers (Amazon + Walmart)
    print(f"\n{'='*65}")
    print(f"SCRAPING AMAZON + WALMART via ScraperAPI")
    print(f"{'='*65}")

    for retailer in SCRAPER_RETAILERS:
        rname   = retailer["name"]
        catalog = fetch_scraper_retailer(retailer)
        if not catalog:
            print(f"  ⚠ No results for {rname}")
            continue

        print(f"\nMatching {len(BLINK_SKUS)} SKUs:")
        for sku in BLINK_SKUS:
            item, score, reason = match_sku(sku, catalog)
            ref = sku["amazon_price"]
            if item:
                delta     = item["price"] - ref
                delta_str = f"+${delta:.2f}" if delta >= 0 else f"-${abs(delta):.2f}"
                print(f"  ✓ [{score:>3}] {sku['short_name']:<40} ${item['price']:>7} ({delta_str}) | {item['title'][:40]}")
                all_rows.append({
                    "sku_query":       sku["short_name"],
                    "segment":         sku["segment"],
                    "retailer":        rname,
                    "title":           item["title"][:80],
                    "price":           item["price"],
                    "original_price":  item.get("original_price"),
                    "ref_price":       ref,
                    "price_vs_amazon": round(delta, 2),
                    "pct_vs_amazon":   round(delta / ref * 100, 1),
                    "in_stock":        item["in_stock"],
                    "delivery":        item["delivery"],
                    "link":            item["link"],
                    "fuzzy_score":     score,
                    "matched_title":   item["title"][:80],
                    "fail_reason":     "",
                    "scraped_at":      datetime.now().strftime("%Y-%m-%d %H:%M"),
                })
            else:
                print(f"  ✗ [{reason:>12}] {sku['short_name']:<40} not carried / no match")
        time.sleep(1)

    # ── Recompute price_vs_amazon using LIVE scraped Amazon price (not ref_price)
    df = pd.DataFrame(all_rows)
    amz_prices = df[df["retailer"]=="Amazon"].set_index("sku_query")["price"]
    def recompute_delta(row):
        amz = amz_prices.get(row["sku_query"])
        if amz and row["retailer"] != "Amazon":
            row["price_vs_amazon"] = round(row["price"] - amz, 2)
            row["pct_vs_amazon"]   = round((row["price"] - amz) / amz * 100, 1)
        elif row["retailer"] == "Amazon":
            row["price_vs_amazon"] = 0.0
            row["pct_vs_amazon"]   = 0.0
        return row
    df = df.apply(recompute_delta, axis=1)

    # ── Save
    out = os.path.join(OUTPUT_DIR, "blink_pricing.csv")
    df.to_csv(out, index=False)

    # ── Summary
    print(f"\n{'='*65}")
    print(f"COMPLETE — {len(df)} rows | {out}")
    print(f"{'='*65}")

    all_ret = [r["name"] for r in SCRAPER_RETAILERS] + [r["name"] for r in SERPER_RETAILERS]
    print(f"\nRetailer coverage:")
    for ret in all_ret:
        n   = len(df[df["retailer"]==ret])
        bar = "█" * n + "░" * (len(BLINK_SKUS)-n)
        print(f"  {ret:<15} {bar}  {n}/{len(BLINK_SKUS)}")

    print(f"\nPrice matrix:")
    if len(df) > 0:
        pivot = df.pivot_table(index="sku_query", columns="retailer", values="price", aggfunc="min")
        cols  = [c for c in all_ret if c in pivot.columns]
        print(pivot[cols].round(2).to_string())

        gaps = df[df["retailer"] != "Amazon"].copy()
        gaps = gaps[gaps["price_vs_amazon"].abs() > 3].sort_values("price_vs_amazon", key=abs, ascending=False)
        if len(gaps):
            print(f"\nPrice gaps > $3 vs Amazon:")
            for _, r in gaps.iterrows():
                d = "▲ HIGHER" if r["price_vs_amazon"] > 0 else "▼ LOWER"
                print(f"  {d} ${abs(r['price_vs_amazon']):>6.2f} | {r['retailer']:<12} | {r['sku_query']}")

if __name__ == "__main__":
    main()
