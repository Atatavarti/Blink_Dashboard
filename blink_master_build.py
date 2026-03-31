import requests
from bs4 import BeautifulSoup
import pandas as pd
import re
import time
import random
import os
from datetime import datetime

# ============================================================
# CONFIG
# ============================================================
API_KEY    = "530ff4d36e145f09ef0d5e76d94a374e"
OUTPUT_DIR = os.path.expanduser("~/Desktop/Blink_Dashboard/data")
EXISTING_CSV = os.path.join(OUTPUT_DIR, "blink_full_20260329_165836.csv")

DOORBELL_NODE = {
    "node_id":  "21614611011",
    "label":    "doorbell",
    "name":     "Video Doorbells",
    "url":      "https://www.amazon.com/s?rh=n:21614611011&s=exact-aware-popularity-rank",
    "pages":    4,   # ~80 products
}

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
    "kasa":         "Kasa Smart",
    "amazon":       "Amazon",
    "swann":        "Swann",
    "night owl":    "Night Owl",
}

RESOLUTION_PATTERNS = [
    (r'4k|4\s*k\s*uhd|3840',   "4K"),
    (r'2k\+|2\.5k|2560|2304',  "2K+"),
    (r'\b2k\b|1440p|2048',     "2K"),
    (r'1080p|full\s*hd|1920',  "1080p"),
    (r'720p|hd\b',             "720p"),
]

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

# ============================================================
# HELPERS
# ============================================================

def get_soup(url):
    payload = {"api_key": API_KEY, "url": url, "country_code": "us"}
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
    for pattern, label in RESOLUTION_PATTERNS:
        if re.search(pattern, title, re.I):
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
    return any(x in title.lower() for x in [
        "subscription", "plan required", "plus subscription",
        "subscription required", "with plan"
    ])


def fix_units_sold_num(badge):
    """10K+ → 10000 | 5K+ → 5000 | 300+ → 300 | 50+ → 50"""
    if pd.isna(badge):
        return 0
    s = str(badge).strip().lower()
    m = re.search(r'([\d,]+)\s*(k?)\+?', s)
    if m:
        try:
            num    = int(m.group(1).replace(',', ''))
            suffix = m.group(2)
            if suffix == 'k':
                num *= 1000
            return num
        except:
            return 0
    return 0


def extract_rating_safe(soup):
    """
    Precise rating extraction — only look inside
    #averageCustomerReviews to avoid price/other numeric spans.
    Falls back to 'X out of 5 stars' pattern search.
    """
    # Primary: scoped to review block
    review_block = soup.find("div", {"id": "averageCustomerReviews"})
    if review_block:
        span = review_block.find("span", {"class": "a-icon-alt"})
        if span:
            m = re.search(r'([\d.]+)\s+out of\s+5', span.text)
            if m:
                try:
                    r = float(m.group(1))
                    return r if r <= 5.0 else None
                except:
                    pass

    # Fallback: any span with explicit "out of 5" phrasing
    for span in soup.find_all("span", {"class": "a-icon-alt"}):
        m = re.search(r'([\d.]+)\s+out of\s+5', span.text)
        if m:
            try:
                r = float(m.group(1))
                if r <= 5.0:
                    return r
            except:
                pass
    return None


def extract_review_count_safe(soup):
    elem = soup.find("span", {"id": "acrCustomerReviewText"})
    if elem:
        m = re.search(r'([\d,]+)', elem.text)
        if m:
            try:
                return int(m.group(1).replace(',', ''))
            except:
                pass
    return None


def scrape_product(asin, node_label, node_name):
    url = f"https://www.amazon.com/dp/{asin}"
    try:
        soup = get_soup(url)

        # Title
        title_elem = soup.find("span", {"id": "productTitle"})
        title = title_elem.text.strip() if title_elem else None

        # Brand
        brand_elem = soup.find("a", {"id": "bylineInfo"})
        brand_raw  = None
        if brand_elem:
            brand_raw = re.sub(
                r'^(Visit the|Brand:)\s*', '',
                brand_elem.text.strip(), flags=re.I
            ).replace(" Store", "").strip()
        brand = standardize_brand(brand_raw)

        segment               = detect_segment(title)
        resolution            = extract_resolution(title)
        camera_count          = extract_camera_count(title)
        subscription_required = requires_subscription(title)

        # Price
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

        # Original price
        original_price = None
        orig_elem = soup.find("span", {"class": "a-price a-text-price"})
        if orig_elem:
            m = re.search(r'([\d.]+)', orig_elem.get_text().replace(',', ''))
            if m:
                try:
                    original_price = float(m.group(1))
                except:
                    pass

        discount_pct = None
        if price and original_price and original_price > price:
            discount_pct = round((original_price - price) / original_price * 100, 1)

        # Rating — FIXED
        rating = extract_rating_safe(soup)

        # Review count — FIXED
        review_count = extract_review_count_safe(soup)

        # Units sold badge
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

        units_sold_num = fix_units_sold_num(units_sold)

        # Image count
        image_count = 0
        image_block = soup.find("div", {"id": "altImages"})
        if image_block:
            image_count = len(
                image_block.find_all("li", {"class": "imageThumbnail"})
            )

        # Bullet count
        bullet_count = 0
        feature_div  = soup.find("div", {"id": "feature-bullets"})
        if feature_div:
            bullet_count = len([b for b in feature_div.find_all("li") if b.text.strip()])

        has_aplus = soup.find("div", {"id": "aplus"}) is not None
        has_video = soup.find("div", {"id": "vse-vwdp-container"}) is not None
        is_prime  = soup.find("i",   {"class": "a-icon-prime"}) is not None

        availability = None
        avail_elem   = soup.find("div", {"id": "availability"})
        if avail_elem:
            availability = avail_elem.text.strip()[:80]

        pdp_score  = 0
        pdp_score += 20 if image_count  >= 6 else (10 if image_count  >= 3 else 0)
        pdp_score += 20 if bullet_count >= 5 else (10 if bullet_count >= 3 else 0)
        pdp_score += 25 if has_aplus         else 0
        pdp_score += 15 if has_video         else 0
        pdp_score += 10 if resolution        else 0
        pdp_score += 10 if review_count and review_count >= 100 else 0

        return {
            "asin":                  asin,
            "title":                 title,
            "brand_raw":             brand_raw,
            "brand":                 brand,
            "segment":               segment,
            "resolution":            resolution,
            "camera_count":          camera_count,
            "subscription_required": subscription_required,
            "price":                 price,
            "original_price":        original_price,
            "discount_pct":          discount_pct,
            "rating":                rating,
            "review_count":          review_count,
            "units_sold_badge":      units_sold,
            "units_sold_num":        units_sold_num,
            "image_count":           image_count,
            "bullet_count":          bullet_count,
            "has_aplus":             has_aplus,
            "has_video":             has_video,
            "pdp_score":             pdp_score,
            "is_prime":              is_prime,
            "availability":          availability,
            "node_label":            node_label,
            "node_name":             node_name,
            "url":                   url,
            "scraped_at":            datetime.now().strftime("%Y-%m-%d %H:%M"),
        }
    except Exception as e:
        print(f"    ✗ {asin}: {e}")
        return None


# ============================================================
# STEP 1 — FIX EXISTING DATA
# ============================================================

def fix_existing(df):
    print(f"\n{'='*60}")
    print("STEP 1: FIXING EXISTING DATA")
    print(f"{'='*60}")

    original_count = len(df)

    # Remove Like-New / Renewed / Refurb
    refurb_mask = df['title'].str.contains(
        'Like-New|Renewed|Refurb', case=False, na=False
    )
    print(f"  Removing refurb/like-new: {refurb_mask.sum()} rows")
    df = df[~refurb_mask].copy()

    # Fix impossible ratings — add rating_fixed column
    # Keep original rating for reference, add clean version
    def fix_rating(val):
        try:
            r = float(val)
            return r if r <= 5.0 else None
        except:
            return None

    bad_ratings = (df['rating'] > 5.0).sum()
    print(f"  Fixing impossible ratings (>5.0): {bad_ratings} rows → set to None")
    df['rating'] = df['rating'].apply(fix_rating)

    # Fix units_sold_num — K multiplier
    print(f"  Fixing units_sold_num (applying K multiplier)...")
    df['units_sold_num'] = df['units_sold_badge'].apply(fix_units_sold_num)

    # Verify fix
    sample = df[df['units_sold_badge'].notna()][
        ['units_sold_badge', 'units_sold_num']
    ].drop_duplicates().sort_values('units_sold_num', ascending=False).head(8)
    print(f"\n  Units sold sample (after fix):")
    print(sample.to_string(index=False))

    print(f"\n  Rows before: {original_count} → after: {len(df)}")
    return df


# ============================================================
# STEP 2 — RE-FETCH RATINGS FOR BAD/MISSING ASINS
# ============================================================

def refetch_ratings(df):
    print(f"\n{'='*60}")
    print("STEP 2: RE-FETCHING RATINGS FOR BAD/MISSING ASINs")
    print(f"{'='*60}")

    # Target: rows where rating is null (was >5 or never scraped)
    bad_idx = df[df['rating'].isna()].index.tolist()
    print(f"  ASINs needing rating re-fetch: {len(bad_idx)}")

    if not bad_idx:
        print("  Nothing to re-fetch — all ratings clean")
        return df

    fixed = 0
    for i, idx in enumerate(bad_idx, 1):
        asin = df.at[idx, 'asin']
        print(f"  [{i}/{len(bad_idx)}] Re-fetching {asin}...", end=" ", flush=True)

        try:
            url  = f"https://www.amazon.com/dp/{asin}"
            soup = get_soup(url)

            rating       = extract_rating_safe(soup)
            review_count = extract_review_count_safe(soup)

            if rating:
                df.at[idx, 'rating']       = rating
                df.at[idx, 'review_count'] = review_count
                print(f"✓ {rating}★ ({review_count:,} reviews)" if review_count else f"✓ {rating}★")
                fixed += 1
            else:
                print("✗ Still no rating")

            time.sleep(random.uniform(2, 3))

        except Exception as e:
            print(f"✗ Error: {e}")

    print(f"\n  Fixed {fixed}/{len(bad_idx)} ratings")
    return df


# ============================================================
# STEP 3 — SCRAPE DOORBELL NODE
# ============================================================

def collect_asins(node, existing_asins):
    asins = []
    seen  = set(existing_asins)

    print(f"\n{'='*60}")
    print(f"STEP 3: SCRAPING {node['name']} ({node['pages']} pages)")
    print(f"  Skipping {len(existing_asins)} already-scraped ASINs")
    print(f"{'='*60}")

    for page in range(1, node["pages"] + 1):
        url = f"{node['url']}&page={page}"
        try:
            soup     = get_soup(url)
            products = soup.find_all("div", {"data-asin": True})

            if not products:
                print(f"  Page {page}: No products — stopping")
                break

            count = 0
            for p in products:
                asin = p.get("data-asin")
                if asin and len(asin) == 10 and asin not in seen:
                    seen.add(asin)
                    asins.append({
                        "asin":       asin,
                        "node_label": node["label"],
                        "node_name":  node["name"],
                    })
                    count += 1

            print(f"  Page {page}: +{count} new ASINs | Running: {len(asins)}")
            time.sleep(random.uniform(2, 3))

        except Exception as e:
            print(f"  Page {page} error: {e}")

    print(f"  ✓ {len(asins)} new doorbell ASINs to scrape")
    return asins


def scrape_doorbell_products(records):
    products = []
    failed   = 0

    for i, rec in enumerate(records, 1):
        asin = rec["asin"]
        print(
            f"  [{i:>3}/{len(records)}] {asin}...",
            end=" ", flush=True
        )

        product = scrape_product(asin, rec["node_label"], rec["node_name"])

        if product:
            products.append(product)
            brand   = product["brand"] or "?"
            seg     = product["segment"] or "?"
            price   = f"${product['price']:.2f}" if product["price"] else "N/A"
            rating  = f"{product['rating']}★" if product["rating"] else "N/A"
            units   = product["units_sold_badge"] or "N/A"
            print(f"✓  {brand:<12} | {seg:<12} | {price:<8} | {rating:<8} | {units}")
        else:
            failed += 1
            print("✗ Failed")

        time.sleep(random.uniform(2, 4))

    print(f"\n  ✓ Scraped: {len(products)} | ✗ Failed: {failed}")
    return pd.DataFrame(products)


# ============================================================
# STEP 4 — MERGE & SAVE MASTER
# ============================================================

def build_master(df_existing, df_doorbell, timestamp):
    print(f"\n{'='*60}")
    print("STEP 4: BUILDING MASTER CSV")
    print(f"{'='*60}")

    # Deduplicate doorbell against existing
    existing_asins  = set(df_existing['asin'].tolist())
    df_door_new     = df_doorbell[~df_doorbell['asin'].isin(existing_asins)]
    print(f"  Existing rows:         {len(df_existing)}")
    print(f"  Doorbell scraped:      {len(df_doorbell)}")
    print(f"  Doorbell new (deduped):{len(df_door_new)}")

    df_master = pd.concat([df_existing, df_door_new], ignore_index=True)
    print(f"  Master total:          {len(df_master)}")

    # Save
    master_file = os.path.join(OUTPUT_DIR, f"blink_master_{timestamp}.csv")
    df_master.to_csv(master_file, index=False)
    print(f"\n  ✓ Saved: {master_file}")

    return df_master, master_file


# ============================================================
# SUMMARY
# ============================================================

def print_summary(df):
    print(f"\n{'='*60}")
    print("MASTER DATA SUMMARY")
    print(f"{'='*60}")
    print(f"Total products: {len(df)}")

    key_brands = ['Blink','Ring','Wyze','Eufy','Arlo','TP-Link Tapo','SimpliSafe','Google Nest']
    print(f"\n{'Brand':<15} {'SKUs':>5} {'Avg $':>8} {'Rating':>8} {'Avg Rev':>10} {'A+':>6} {'Units Top':>12}")
    print("-"*70)
    for brand in key_brands:
        b = df[df['brand'] == brand]
        if len(b) == 0:
            continue
        avg_p  = b['price'].mean()
        avg_r  = b['rating'].mean()
        avg_rv = b['review_count'].mean()
        aplus  = f"{b['has_aplus'].sum()}/{len(b)}"
        top_u  = b['units_sold_badge'].value_counts().index[0] if b['units_sold_badge'].notna().any() else "N/A"
        print(f"{brand:<15} {len(b):>5} {avg_p:>8.2f} {avg_r:>8.2f} {avg_rv:>10,.0f} {aplus:>6} {top_u:>12}")

    print(f"\nSegment breakdown:")
    for seg, cnt in df['segment'].value_counts().items():
        print(f"  {seg:<25} {cnt}")

    print(f"\nDoorbell segment (new):")
    door = df[df['node_label'] == 'doorbell']
    print(f"  Total doorbell products: {len(door)}")
    for brand, cnt in door['brand'].value_counts().head(8).items():
        print(f"  {brand:<20} {cnt}")

    print(f"\nUnits sold distribution (top tiers):")
    print(df['units_sold_badge'].value_counts().head(10).to_string())

    print(f"\nRating quality:")
    print(f"  Has rating:    {df['rating'].notna().sum()}/{len(df)}")
    print(f"  Rating > 5:    {(df['rating'] > 5.0).sum()} (should be 0)")
    print(f"  Avg rating:    {df['rating'].mean():.2f}")


# ============================================================
# MAIN
# ============================================================

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    print("="*60)
    print("BLINK MASTER BUILD — DOORBELL + FIXES")
    print(f"{'='*60}")
    print("Steps:")
    print("  1. Fix existing CSV (refurb removal, rating cap, units K fix)")
    print("  2. Re-fetch ratings for null/bad rows")
    print("  3. Scrape doorbell node (4 pages)")
    print("  4. Merge → master CSV")
    print("="*60)

    # Load existing
    print(f"\nLoading: {EXISTING_CSV}")
    df = pd.read_csv(EXISTING_CSV)
    print(f"  Loaded {len(df)} rows")

    # Step 1: Fix existing
    df = fix_existing(df)

    # Step 2: Re-fetch bad ratings
    df = refetch_ratings(df)

    # Step 3: Scrape doorbell node
    existing_asins  = df['asin'].tolist()
    doorbell_records = collect_asins(DOORBELL_NODE, existing_asins)

    df_doorbell = pd.DataFrame()
    if doorbell_records:
        df_doorbell = scrape_doorbell_products(doorbell_records)
    else:
        print("  No new doorbell ASINs found")

    # Step 4: Merge
    if len(df_doorbell) > 0:
        df_master, master_file = build_master(df, df_doorbell, timestamp)
    else:
        master_file = os.path.join(OUTPUT_DIR, f"blink_master_{timestamp}.csv")
        df.to_csv(master_file, index=False)
        df_master = df
        print(f"  No doorbell data to merge — saved fixed data as master")
        print(f"  ✓ Saved: {master_file}")

    # Summary
    print_summary(df_master)

    print(f"\n{'='*60}")
    print("DONE")
    print(f"  Master file: {master_file}")
    print(f"  Paste filename + summary here → start dashboard build")
    print(f"{'='*60}")

    return df_master


if __name__ == "__main__":
    df = main()
