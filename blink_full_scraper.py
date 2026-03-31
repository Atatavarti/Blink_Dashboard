import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import random
import re
from datetime import datetime
import os

# ============================================================
# CONFIG
# ============================================================
API_KEY = "530ff4d36e145f09ef0d5e76d94a374e"
OUTPUT_DIR = os.path.expanduser("~/Desktop/Blink_Dashboard/data")

NODES = [
    {
        "node_id":  "14248481",
        "label":    "surveillance_video",
        "name":     "Surveillance Video Equipment",
        "url":      "https://www.amazon.com/s?rh=n:14248481&s=exact-aware-popularity-rank",
        "pages":    8,
    },
    {
        "node_id":  "3180341",
        "label":    "security_systems",
        "name":     "Home Security Systems",
        "url":      "https://www.amazon.com/s?rh=n:3180341&s=exact-aware-popularity-rank",
        "pages":    5,
    },
    {
        "node_id":  "11041121",
        "label":    "accessories",
        "name":     "Security & Surveillance Accessories",
        "url":      "https://www.amazon.com/s?rh=n:11041121&s=exact-aware-popularity-rank",
        "pages":    4,
    },
]

# ============================================================
# LOOKUP TABLES
# ============================================================

BRAND_MAP = {
    "blink":        "Blink",
    "ring":         "Ring",
    "arlo":         "Arlo",
    "wyze":         "Wyze",
    "eufy":         "Eufy",
    "google nest":  "Google Nest",
    "nest cam":     "Google Nest",
    "nest":         "Google Nest",
    "simplisafe":   "SimpliSafe",
    "reolink":      "Reolink",
    "lorex":        "Lorex",
    "tp-link":      "TP-Link Tapo",
    "tapo":         "TP-Link Tapo",
    "amcrest":      "Amcrest",
    "zosi":         "Zosi",
    "annke":        "Annke",
    "hikvision":    "Hikvision",
    "swann":        "Swann",
    "night owl":    "Night Owl",
    "kasa":         "Kasa Smart",
    "amazon":       "Amazon",
}

# Order matters — more specific first
SEGMENT_KEYWORDS = [
    ("video doorbell",  "Doorbell"),
    ("doorbell",        "Doorbell"),
    ("door bell",       "Doorbell"),
    ("floodlight",      "Floodlight"),
    ("flood light",     "Floodlight"),
    ("outdoor",         "Outdoor Camera"),
    ("exterior",        "Outdoor Camera"),
    ("indoor",          "Indoor Camera"),
    ("pan tilt",        "Indoor Camera"),
    ("mini",            "Indoor Camera"),
    ("ptz",             "PTZ Camera"),
    ("sync module",     "Accessory"),
    ("battery pack",    "Accessory"),
    ("power adapter",   "Accessory"),
    ("solar panel",     "Accessory"),
    ("wall mount",      "Accessory"),
    ("mount",           "Accessory"),
    ("bracket",         "Accessory"),
    ("flash drive",     "Accessory"),
    ("nvr",             "NVR/DVR System"),
    ("dvr",             "NVR/DVR System"),
    ("system",          "System/Bundle"),
    ("bundle",          "System/Bundle"),
]

RESOLUTION_PATTERNS = [
    (r'4k|4\s*k\s*uhd|3840',    "4K"),
    (r'2k\+|2\.5k|2560|2304',   "2K+"),
    (r'\b2k\b|1440p|2048',      "2K"),
    (r'1080p|full\s*hd|1920',   "1080p"),
    (r'720p|hd\b',              "720p"),
]

# ============================================================
# HELPERS
# ============================================================

def get_soup(url):
    payload = {
        "api_key":      API_KEY,
        "url":          url,
        "country_code": "us",
    }
    r = requests.get("https://api.scraperapi.com/", params=payload, timeout=30)
    r.raise_for_status()
    return BeautifulSoup(r.text, "html.parser")


def standardize_brand(brand_raw):
    if not brand_raw:
        return "Other"
    b = brand_raw.lower()
    for key, standard in BRAND_MAP.items():
        if key in b:
            return standard
    return brand_raw.strip()


def detect_segment(title):
    if not title:
        return "Unknown"
    t = title.lower()
    for keyword, segment in SEGMENT_KEYWORDS:
        if keyword in t:
            return segment
    return "Camera (General)"


def extract_resolution(title):
    if not title:
        return None
    t = title.lower()
    for pattern, label in RESOLUTION_PATTERNS:
        if re.search(pattern, t, re.I):
            return label
    return None


def extract_camera_count(title):
    if not title:
        return None
    m = re.search(r'(\d+)\s*[-]?\s*camera', title, re.I)
    if m:
        try:
            return int(m.group(1))
        except:
            pass
    return None


def requires_subscription(title):
    if not title:
        return False
    t = title.lower()
    return any(x in t for x in [
        "subscription", "plan required", "plus subscription",
        "subscription required", "with plan"
    ])


# ============================================================
# STEP 1 — COLLECT ASINs FROM CATEGORY PAGES
# ============================================================

def collect_asins(node):
    asins = []
    seen  = set()

    print(f"\n{'='*60}")
    print(f"NODE: {node['name']} ({node['pages']} pages)")
    print(f"{'='*60}")

    for page in range(1, node["pages"] + 1):
        url = f"{node['url']}&page={page}"
        try:
            soup     = get_soup(url)
            products = soup.find_all("div", {"data-asin": True})

            if not products:
                print(f"  Page {page}: No products — stopping early")
                break

            page_count = 0
            for p in products:
                asin = p.get("data-asin")
                if asin and len(asin) == 10 and asin not in seen:
                    seen.add(asin)
                    asins.append({
                        "asin":       asin,
                        "node_id":    node["node_id"],
                        "node_label": node["label"],
                        "node_name":  node["name"],
                    })
                    page_count += 1

            print(f"  Page {page}: +{page_count} ASINs | Running: {len(asins)}")
            time.sleep(random.uniform(2, 3))

        except Exception as e:
            print(f"  Page {page} error: {e}")
            continue

    print(f"  ✓ {len(asins)} ASINs from '{node['name']}'")
    return asins


# ============================================================
# STEP 2 — SCRAPE PRODUCT DETAIL PAGE
# ============================================================

def scrape_product(record):
    asin       = record["asin"]
    node_label = record["node_label"]
    node_name  = record["node_name"]
    url        = f"https://www.amazon.com/dp/{asin}"

    try:
        soup = get_soup(url)

        # --- Title ---
        title_elem = soup.find("span", {"id": "productTitle"})
        title = title_elem.text.strip() if title_elem else None

        # --- Brand ---
        brand_elem = soup.find("a", {"id": "bylineInfo"})
        brand_raw  = None
        if brand_elem:
            brand_raw = re.sub(
                r'^(Visit the|Brand:)\s*', '',
                brand_elem.text.strip(), flags=re.I
            ).replace(" Store", "").strip()
        brand = standardize_brand(brand_raw)

        # --- Derived fields from title ---
        segment              = detect_segment(title)
        resolution           = extract_resolution(title)
        camera_count         = extract_camera_count(title)
        subscription_required = requires_subscription(title)

        # --- Price ---
        price       = None
        price_whole = soup.find("span", {"class": "a-price-whole"})
        if price_whole:
            whole = price_whole.text.strip().replace(',', '').replace('.', '')
            frac_elem = soup.find("span", {"class": "a-price-fraction"})
            frac = frac_elem.text.strip() if frac_elem else "00"
            try:
                price = float(f"{whole}.{frac}")
            except:
                pass

        # --- Original / list price ---
        original_price = None
        orig_elem = soup.find("span", {"class": "a-price a-text-price"})
        if orig_elem:
            orig_text = orig_elem.get_text()
            m = re.search(r'([\d.]+)', orig_text.replace(',', ''))
            if m:
                try:
                    original_price = float(m.group(1))
                except:
                    pass

        # --- Discount % ---
        discount_pct = None
        if price and original_price and original_price > price:
            discount_pct = round((original_price - price) / original_price * 100, 1)

        # --- Rating ---
        rating      = None
        rating_elem = soup.find("span", {"class": "a-icon-alt"})
        if rating_elem:
            m = re.search(r'([\d.]+)', rating_elem.text)
            if m:
                rating = float(m.group(1))

        # --- Review count ---
        review_count = None
        review_elem  = soup.find("span", {"id": "acrCustomerReviewText"})
        if review_elem:
            m = re.search(r'([\d,]+)', review_elem.text)
            if m:
                review_count = int(m.group(1).replace(',', ''))

        # --- Units sold badge ---
        units_sold  = None
        bought_elem = soup.find(
            "span", {"id": "social-proofing-faceout-title-tk_bought"}
        )
        if bought_elem:
            units_sold = bought_elem.text.strip()
        else:
            bought_text = soup.find(
                string=re.compile(r'bought in past month', re.I)
            )
            if bought_text:
                m = re.search(r'([\d,]+\+?)\s+bought', bought_text, re.I)
                if m:
                    units_sold = m.group(1)

        # --- Units sold as number (for sorting/charting) ---
        units_sold_num = None
        if units_sold:
            m = re.search(r'([\d,]+)', units_sold.replace(',', ''))
            if m:
                try:
                    units_sold_num = int(m.group(1).replace(',', ''))
                except:
                    pass

        # --- Image count ---
        image_count = 0
        image_block = soup.find("div", {"id": "altImages"})
        if image_block:
            image_count = len(
                image_block.find_all("li", {"class": "imageThumbnail"})
            )

        # --- Bullet count ---
        bullet_count = 0
        feature_div  = soup.find("div", {"id": "feature-bullets"})
        if feature_div:
            bullet_count = len([
                b for b in feature_div.find_all("li")
                if b.text.strip()
            ])

        # --- Content flags ---
        has_aplus = soup.find("div", {"id": "aplus"}) is not None
        has_video = soup.find("div", {"id": "vse-vwdp-container"}) is not None
        is_prime  = soup.find("i",   {"class": "a-icon-prime"}) is not None

        # --- Availability ---
        availability = None
        avail_elem   = soup.find("div", {"id": "availability"})
        if avail_elem:
            availability = avail_elem.text.strip()[:80]

        # --- PDP quality score (0-100) ---
        # Simple weighted score for the PDP quality tab
        pdp_score = 0
        pdp_score += 20 if image_count >= 6  else (10 if image_count >= 3 else 0)
        pdp_score += 20 if bullet_count >= 5 else (10 if bullet_count >= 3 else 0)
        pdp_score += 25 if has_aplus         else 0
        pdp_score += 15 if has_video         else 0
        pdp_score += 10 if resolution        else 0
        pdp_score += 10 if review_count and review_count >= 100 else 0

        return {
            # Identity
            "asin":                 asin,
            "title":                title,
            "brand_raw":            brand_raw,
            "brand":                brand,
            # Classification
            "segment":              segment,
            "resolution":           resolution,
            "camera_count":         camera_count,
            "subscription_required": subscription_required,
            # Pricing
            "price":                price,
            "original_price":       original_price,
            "discount_pct":         discount_pct,
            # Demand signals
            "rating":               rating,
            "review_count":         review_count,
            "units_sold_badge":     units_sold,
            "units_sold_num":       units_sold_num,
            # PDP quality
            "image_count":          image_count,
            "bullet_count":         bullet_count,
            "has_aplus":            has_aplus,
            "has_video":            has_video,
            "pdp_score":            pdp_score,
            # Logistics
            "is_prime":             is_prime,
            "availability":         availability,
            # Metadata
            "node_label":           node_label,
            "node_name":            node_name,
            "url":                  url,
            "scraped_at":           datetime.now().strftime("%Y-%m-%d %H:%M"),
        }

    except Exception as e:
        print(f"    ✗ {asin}: {e}")
        return None


# ============================================================
# MAIN
# ============================================================

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    print("="*60)
    print("BLINK FULL SCRAPER")
    print(f"Nodes: {len(NODES)} | Est. products: ~340 | Est. credits: ~370")
    print(f"Output: {OUTPUT_DIR}")
    print("="*60)

    # ---- Step 1: Collect ASINs ----
    all_records = []
    for node in NODES:
        records = collect_asins(node)
        all_records.extend(records)

    # Deduplicate — first occurrence = highest-ranked node
    seen           = set()
    unique_records = []
    for r in all_records:
        if r["asin"] not in seen:
            seen.add(r["asin"])
            unique_records.append(r)

    print(f"\n{'='*60}")
    print(f"Total unique ASINs: {len(unique_records)}")
    print(f"Starting product detail scrape...")
    print(f"{'='*60}")

    # Save ASIN list as checkpoint
    asin_file = os.path.join(OUTPUT_DIR, f"asins_{timestamp}.txt")
    with open(asin_file, "w") as f:
        for r in unique_records:
            f.write(f"{r['asin']}\t{r['node_label']}\n")
    print(f"✓ ASINs saved: {asin_file}\n")

    # ---- Step 2: Scrape product pages ----
    products = []
    failed   = 0

    for i, record in enumerate(unique_records, 1):
        asin = record["asin"]
        print(
            f"[{i:>3}/{len(unique_records)}] {asin} [{record['node_label'][:12]}]...",
            end=" ", flush=True
        )

        product = scrape_product(record)

        if product:
            products.append(product)
            brand   = product["brand"] or "?"
            seg     = product["segment"] or "?"
            price   = f"${product['price']:.2f}" if product["price"] else "N/A"
            reviews = f"{product['review_count']:,}" if product["review_count"] else "N/A"
            units   = product["units_sold_badge"] or "N/A"
            res     = product["resolution"] or "-"
            print(f"✓  {brand:<12} | {seg:<20} | {price:<8} | {reviews:>8} rev | {units:<20} | {res}")
        else:
            failed += 1
            print("✗ Failed")

        time.sleep(random.uniform(2, 4))

        # Checkpoint every 50 products
        if i % 50 == 0:
            df_temp = pd.DataFrame(products)
            ckpt    = os.path.join(OUTPUT_DIR, f"checkpoint_{i}_{timestamp}.csv")
            df_temp.to_csv(ckpt, index=False)
            print(f"\n  → Checkpoint saved: {len(products)} products → {ckpt}\n")

    # ---- Final save ----
    df       = pd.DataFrame(products)
    out_file = os.path.join(OUTPUT_DIR, f"blink_full_{timestamp}.csv")
    df.to_csv(out_file, index=False)

    # ---- Summary ----
    print(f"\n{'='*60}")
    print("SCRAPE COMPLETE")
    print(f"{'='*60}")
    print(f"  ✓ Successful : {len(df)}")
    print(f"  ✗ Failed     : {failed}")
    print(f"  Saved        : {out_file}")

    print(f"\nBrand breakdown:")
    for brand, count in df["brand"].value_counts().items():
        tag = "  ← BLINK" if brand == "Blink" else ""
        print(f"  {brand:<25} {count}{tag}")

    print(f"\nSegment breakdown:")
    for seg, count in df["segment"].value_counts().items():
        print(f"  {seg:<25} {count}")

    print(f"\nResolution breakdown:")
    for res, count in df["resolution"].value_counts().items():
        print(f"  {res:<10} {count}")

    blink_df = df[df["brand"] == "Blink"]
    print(f"\nBlink SKUs: {len(blink_df)}")
    if len(blink_df) > 0:
        print(f"  Price range:   ${blink_df['price'].min():.2f} — ${blink_df['price'].max():.2f}")
        print(f"  Avg rating:    {blink_df['rating'].mean():.2f}")
        print(f"  Avg reviews:   {blink_df['review_count'].mean():,.0f}")
        print(f"  Has A+:        {blink_df['has_aplus'].sum()}/{len(blink_df)}")
        print(f"  Has video:     {blink_df['has_video'].sum()}/{len(blink_df)}")
        print(f"  Avg PDP score: {blink_df['pdp_score'].mean():.1f}/100")
        print(f"\n  Blink SKU list:")
        for _, row in blink_df.iterrows():
            print(f"    [{row['node_label']}] {str(row['title'])[:65]}")
            print(f"      ${row['price']} | {row['units_sold_badge']} | PDP: {row['pdp_score']}/100 | A+: {row['has_aplus']}")

    print(f"\n{'='*60}")
    print("Next: paste this output + the CSV filename here")
    print("We'll build the dashboard on top of this data")
    print(f"{'='*60}")

    return df


if __name__ == "__main__":
    df = main()
