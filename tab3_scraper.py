"""
Tab 3 Customer Talk Scraper
Collects:
  1. Google Trends — Blink vs Ring vs Wyze search interest (12 months)
  2. YouTube — top videos via Serper /videos endpoint
  3. Reddit — top threads via Serper /search site:reddit.com

Run: python tab3_scraper.py
Out: ~/Desktop/Blink_Dashboard/data/tab3_trends.json
     ~/Desktop/Blink_Dashboard/data/tab3_youtube.json
     ~/Desktop/Blink_Dashboard/data/tab3_reddit.json
"""

import requests
import json
import time
import os
import pandas as pd
from datetime import datetime
from pytrends.request import TrendReq

SERPER_KEY = "095cbd18f484161d52cd027f1dc27792b9221726"
OUTPUT_DIR = os.path.expanduser("~/Desktop/Blink_Dashboard/data")

# ── 1. Google Trends

def fetch_trends():
    print("\n=== GOOGLE TRENDS ===")
    pt = TrendReq(hl='en-US', tz=360, timeout=(10, 25))

    # Search interest over time — 12 months
    keywords = ['Blink camera', 'Ring camera', 'Wyze camera']
    pt.build_payload(keywords, timeframe='today 12-m', geo='US')
    df_time = pt.interest_over_time()
    if 'isPartial' in df_time.columns:
        df_time = df_time.drop(columns=['isPartial'])
    df_time.index = df_time.index.astype(str)
    print(f"✓ Interest over time: {len(df_time)} weeks")

    # 30-day change: last 4 weeks avg vs prior 4 weeks avg
    monthly_change = {}
    for kw in keywords:
        if kw in df_time.columns:
            vals = df_time[kw].values
            if len(vals) >= 8:
                last4  = vals[-4:].mean()
                prior4 = vals[-8:-4].mean()
                change = round(((last4 - prior4) / prior4 * 100) if prior4 > 0 else 0, 1)
            else:
                change = 0
            monthly_change[kw] = change
    print(f"✓ 30-day change: {monthly_change}")

    # Regional interest — US states
    pt.build_payload(['Blink camera'], timeframe='today 12-m', geo='US')
    df_region = pt.interest_by_region(resolution='REGION', inc_low_vol=True)
    df_region = df_region[df_region['Blink camera'] > 0].sort_values('Blink camera', ascending=False)
    print(f"✓ Regional interest: {len(df_region)} states")

    # Related queries for Blink
    pt.build_payload(['Blink camera'], timeframe='today 12-m', geo='US')
    related = pt.related_queries()
    blink_top    = related.get('Blink camera', {}).get('top', pd.DataFrame())
    blink_rising = related.get('Blink camera', {}).get('rising', pd.DataFrame())
    print(f"✓ Related queries: {len(blink_top)} top, {len(blink_rising)} rising")

    # Category breakdown: bucket related queries into themes
    def categorise_queries(df_q):
        cats = {"Setup/Install": 0, "Review/Compare": 0, "Troubleshoot": 0,
                "Subscription": 0, "Accessories": 0, "Other": 0}
        if df_q is None or len(df_q) == 0:
            return cats
        for _, row in df_q.iterrows():
            q = str(row.get("query", "")).lower()
            v = 1
            if any(w in q for w in ["setup", "install", "connect", "sync", "wifi", "how to"]):
                cats["Setup/Install"] += v
            elif any(w in q for w in ["review", "vs", "compare", "better", "worth", "difference"]):
                cats["Review/Compare"] += v
            elif any(w in q for w in ["not working", "problem", "issue", "fix", "offline", "disconn"]):
                cats["Troubleshoot"] += v
            elif any(w in q for w in ["subscription", "plan", "free", "cost", "monthly", "fee"]):
                cats["Subscription"] += v
            elif any(w in q for w in ["mount", "battery", "accessory", "sync module", "adapter"]):
                cats["Accessories"] += v
            else:
                cats["Other"] += v
        return {k: v for k, v in cats.items() if v > 0}

    combined_q = pd.concat([blink_top, blink_rising]) if (len(blink_top) > 0 or len(blink_rising) > 0) else pd.DataFrame()
    search_categories = categorise_queries(combined_q if len(combined_q) > 0 else None)
    print(f"✓ Search categories: {search_categories}")

    out = {
        "scraped_at":        datetime.now().strftime("%Y-%m-%d %H:%M"),
        "interest_time":     df_time.to_dict(),
        "interest_region":   df_region['Blink camera'].head(15).to_dict(),
        "related_top":       blink_top.head(10).to_dict('records') if len(blink_top) else [],
        "related_rising":    blink_rising.head(10).to_dict('records') if len(blink_rising) else [],
        "monthly_change":    monthly_change,
        "search_categories": search_categories,
    }

    path = os.path.join(OUTPUT_DIR, "tab3_trends.json")
    with open(path, 'w') as f:
        json.dump(out, f)
    print(f"Saved: {path}")
    return out


# ── 2. YouTube via Serper /videos

def fetch_youtube():
    print("\n=== YOUTUBE (Serper /videos) ===")

    queries = [
        {"q": "Blink camera review 2025",         "label": "blink_review"},
        {"q": "Blink vs Ring camera comparison",   "label": "blink_vs_ring"},
        {"q": "Blink camera setup tutorial",       "label": "blink_setup"},
        {"q": "Blink outdoor camera honest review", "label": "blink_honest"},
    ]

    all_videos = []
    for item in queries:
        print(f"  Query: {item['q']}")
        try:
            r = requests.post(
                "https://google.serper.dev/videos",
                headers={"X-API-KEY": SERPER_KEY, "Content-Type": "application/json"},
                # tbs=qdr:y2 = last 2 years, sorted by relevance (most views first)
                json={"q": item['q'], "gl": "us", "num": 10, "tbs": "qdr:y2"},
                timeout=15,
            )
            videos = r.json().get("videos", [])
            print(f"  → {len(videos)} videos")
            for v in videos:
                all_videos.append({
                    "query_label": item['label'],
                    "title":       v.get("title", "")[:100],
                    "channel":     v.get("channel", ""),
                    "link":        v.get("link", ""),
                    "date":        v.get("date", ""),
                    "duration":    v.get("duration", ""),
                    "snippet":     v.get("snippet", "")[:200],
                    "imageUrl":    v.get("imageUrl", ""),
                })
            time.sleep(0.4)
        except Exception as e:
            print(f"  ✗ {e}")

    # Deduplicate by link
    seen, deduped = set(), []
    for v in all_videos:
        if v['link'] not in seen:
            seen.add(v['link'])
            deduped.append(v)

    # ── Fetch transcripts for top 10 videos
    print(f"\nFetching transcripts for top {min(10, len(deduped))} videos...")
    from youtube_transcript_api import YouTubeTranscriptApi
    ytt = YouTubeTranscriptApi()

    def extract_video_id(url):
        import re
        m = re.search(r"(?:v=|youtu\.be/|/embed/)([a-zA-Z0-9_-]{11})", url)
        return m.group(1) if m else None

    for v in deduped[:10]:
        vid_id = extract_video_id(v.get("link",""))
        if not vid_id:
            v["transcript"] = ""
            continue
        try:
            transcript = ytt.fetch(vid_id, languages=["en"])
            # First 600 words — enough for intro + verdict without being too long
            segments = list(transcript)
            words = " ".join(s.text for s in segments)
            words_list = words.split()[:600]
            v["transcript"] = " ".join(words_list)
            print(f"  ✓ {vid_id}: {len(words_list)} words")
        except Exception as e:
            v["transcript"] = ""
            print(f"  ✗ {vid_id}: {type(e).__name__}")
        time.sleep(0.3)

    out = {"scraped_at": datetime.now().strftime("%Y-%m-%d %H:%M"), "videos": deduped}
    path = os.path.join(OUTPUT_DIR, "tab3_youtube.json")
    with open(path, 'w') as f:
        json.dump(out, f)
    print(f"✓ {len(deduped)} unique videos saved: {path}")
    return out


# ── 3. Reddit via Serper /search

def fetch_reddit():
    print("\n=== REDDIT (Serper /search) ===")

    queries = [
        {"q": "site:reddit.com Blink camera review",          "label": "review"},
        {"q": "site:reddit.com Blink camera problems issues",  "label": "issues"},
        {"q": "site:reddit.com Blink vs Ring which better",    "label": "vs_ring"},
        {"q": "site:reddit.com Blink outdoor camera worth it", "label": "worth_it"},
        {"q": "site:reddit.com Blink subscription required",   "label": "subscription"},
    ]

    all_threads = []
    for item in queries:
        print(f"  Query: {item['q'][:55]}")
        try:
            r = requests.post(
                "https://google.serper.dev/search",
                headers={"X-API-KEY": SERPER_KEY, "Content-Type": "application/json"},
                # tbs=qdr:y = last 1 year, sort by date (most recent first)
                json={"q": item['q'], "gl": "us", "num": 10, "tbs": "qdr:y", "sort": "date"},
                timeout=15,
            )
            results = r.json().get("organic", [])
            print(f"  → {len(results)} threads")
            for res in results:
                title = res.get('title', '')
                # Filter to actual Reddit URLs
                link = res.get('link', '')
                if 'reddit.com' not in link:
                    continue
                all_threads.append({
                    "query_label": item['label'],
                    "title":       title[:120],
                    "link":        link,
                    "snippet":     res.get('snippet', '')[:300],
                    "date":        res.get('date', ''),
                    "subreddit":   extract_subreddit(link),
                })
            time.sleep(0.4)
        except Exception as e:
            print(f"  ✗ {e}")

    # Deduplicate by link
    seen, deduped = set(), []
    for t in all_threads:
        if t['link'] not in seen:
            seen.add(t['link'])
            deduped.append(t)

    out = {"scraped_at": datetime.now().strftime("%Y-%m-%d %H:%M"), "threads": deduped}
    path = os.path.join(OUTPUT_DIR, "tab3_reddit.json")
    with open(path, 'w') as f:
        json.dump(out, f)
    print(f"✓ {len(deduped)} unique threads saved: {path}")
    return out


def extract_subreddit(url):
    import re
    m = re.search(r'reddit\.com/r/([^/]+)', url)
    return m.group(1) if m else 'unknown'


# ── Main

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    print("=" * 55)
    print("TAB 3 SCRAPER — Customer Talk")
    print(f"Output: {OUTPUT_DIR}")
    print("=" * 55)

    fetch_trends()
    fetch_youtube()
    fetch_reddit()

    print("\n" + "=" * 55)
    print("DONE — 3 JSON files saved")
    print("=" * 55)


if __name__ == "__main__":
    main()
