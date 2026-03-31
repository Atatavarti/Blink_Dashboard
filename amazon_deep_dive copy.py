import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import re
import os

# ─────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="Blink | Category Intelligence",
    page_icon="📷",
    layout="wide",
)

# ─────────────────────────────────────────────
# CSS — dark mode, mobile responsive
# ─────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600;700&family=DM+Mono:wght@400;500&display=swap');

/* ── Base ── */
html, body, [class*="css"], .stApp {
    font-family: 'DM Sans', sans-serif !important;
    background-color: #0d1117 !important;
    color: #c8d0dc !important;
}
.block-container {
    padding: 0 1rem 2rem 1rem !important;
    max-width: 100% !important;
}

/* ── Top bar ── */
.amz-topbar {
    background: #131921;
    border-bottom: 3px solid #FF9900;
    padding: 12px 20px;
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
    margin: 0 -1rem 24px -1rem;
}
.amz-logo {
    font-size: 20px;
    font-weight: 700;
    color: #FF9900;
    letter-spacing: -0.5px;
    white-space: nowrap;
}
.amz-logo span { color: #fff; }
.amz-title {
    font-size: 13px;
    font-weight: 600;
    color: #ccc;
    padding-left: 14px;
    border-left: 1px solid #37475a;
    white-space: nowrap;
}
.amz-badge {
    background: #FF9900;
    color: #131921;
    font-size: 9px;
    font-weight: 700;
    padding: 3px 9px;
    border-radius: 3px;
    letter-spacing: 0.5px;
    margin-left: auto;
    white-space: nowrap;
}

/* ── Assumption banner ── */
.assumption-bar {
    background: #161d27;
    border-left: 3px solid #FF9900;
    padding: 10px 14px;
    border-radius: 4px;
    color: #7a8fa8;
    font-size: 11px;
    line-height: 1.9;
    font-family: 'DM Mono', monospace;
    margin-bottom: 20px;
    word-break: break-word;
}
.assumption-bar strong { color: #FF9900; }

/* ── KPI cards ── */
.kpi-row {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 12px;
    margin-bottom: 28px;
}
@media (max-width: 768px) {
    .kpi-row { grid-template-columns: repeat(2, 1fr); }
    .amz-badge { display: none; }
    .amz-title { font-size: 11px; }
}
@media (max-width: 480px) {
    .kpi-row { grid-template-columns: 1fr 1fr; }
}
.kpi-card {
    background: #161d27;
    border: 1px solid #1e2a3a;
    border-top: 3px solid #1e2a3a;
    border-radius: 5px;
    padding: 16px 18px;
}
.kpi-card.hl { border-top-color: #FF9900; }
.kpi-label {
    font-size: 10px;
    text-transform: uppercase;
    letter-spacing: 1.5px;
    color: #7a8fa8;
    margin-bottom: 6px;
}
.kpi-value {
    font-size: 26px;
    font-weight: 700;
    color: #e0e6ed;
    line-height: 1;
}
.kpi-card.hl .kpi-value { color: #FF9900; }
.kpi-sub { font-size: 10px; color: #7a8fa8; margin-top: 4px; }

/* ── Section headers ── */
.sec-hdr {
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 2.5px;
    color: #FF9900;
    font-weight: 700;
    margin: 32px 0 14px 0;
    padding-bottom: 8px;
    border-bottom: 1px solid #1e2a3a;
}

/* ── Chart notes ── */
.chart-note {
    font-size: 11px;
    color: #7a8fa8;
    font-style: italic;
    margin-top: 5px;
    font-family: 'DM Mono', monospace;
    padding: 5px 10px;
    background: #111820;
    border-radius: 3px;
    line-height: 1.6;
}

/* ── Gap alert ── */
.gap-alert {
    background: #190d0d;
    border-left: 3px solid #e05252;
    padding: 10px 14px;
    border-radius: 3px;
    color: #c8d0dc;
    font-size: 12px;
    line-height: 1.6;
    margin: 10px 0;
}
.gap-alert strong { color: #e05252; }

/* ─ Tabs ─ */
.stTabs [data-baseweb="tab-list"] { background:#131921 !important; border-bottom:1px solid #1e2a3a !important; }
.stTabs [data-baseweb="tab"] { color:#7a8fa8 !important; font-size:13px !important; font-weight:600 !important; background:transparent !important; }
.stTabs [data-baseweb="tab"]:hover { color:#c8d0dc !important; background:#161d27 !important; }
.stTabs [aria-selected="true"] { color:#FF9900 !important; }
.stTabs [data-baseweb="tab-border"] { background:#FF9900 !important; }
button[role="tab"] { color:#7a8fa8 !important; font-weight:600 !important; font-size:13px !important; }
button[role="tab"][aria-selected="true"] { color:#FF9900 !important; border-bottom:2px solid #FF9900 !important; }

/* ── Hide streamlit chrome ── */
#MainMenu, footer, header { visibility: hidden; }
.stPlotlyChart { background: transparent !important; }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# COLORS — muted dark palette
# ─────────────────────────────────────────────
BRAND_COLORS = {
    'Blink':        '#FF9900',
    'Ring':         '#4a7fa8',
    'Wyze':         '#4a8a72',
    'Eufy':         '#7a6aaa',
    'Arlo':         '#a06a4a',
    'TP-Link Tapo': '#4a7a9a',
    'SimpliSafe':   '#8a5a72',
    'Google':       '#5a8a5a',
    'Other':        '#3a4a5a',
}
SEG_COLORS = {
    'Outdoor Camera': '#4a7fa8',
    'Indoor Camera':  '#4a8a72',
    'Doorbell':       '#7a6aaa',
    'Floodlight':     '#a07040',
    'System/Bundle':  '#4a6a7a',
}

# Plotly base — NO margin here to avoid duplicate key errors
PBASE = dict(
    paper_bgcolor='rgba(0,0,0,0)',
    plot_bgcolor='rgba(0,0,0,0)',
    font=dict(family='DM Sans', color='#9aaabb', size=12),
)

# ─────────────────────────────────────────────
# DATA
# ─────────────────────────────────────────────
DATA_PATH = os.path.join(os.path.dirname(__file__), 'data', 'blink_final.csv')

KEY_SEGMENTS = ['Outdoor Camera', 'Indoor Camera', 'Doorbell', 'Floodlight', 'System/Bundle']

@st.cache_data
def load_data(path):
    """
    blink_final.csv already has units_imputed, was_imputed, revenue_proxy
    pre-calculated correctly (K-multiplier fix + review-ratio imputation applied).
    Just load and standardise Google brand name.
    """
    df = pd.read_csv(path)
    df['brand'] = df['brand'].replace({'Google Nest': 'Google', 'Google LLC': 'Google'})
    return df

df     = load_data(DATA_PATH)
df_key = df[df['segment'].isin(KEY_SEGMENTS)].copy()
imp_pct = round(df['was_imputed'].mean() * 100, 1)

# ── Pricing data
PRICING_PATH = os.path.join(os.path.dirname(__file__), 'data', 'blink_pricing.csv')

@st.cache_data
def load_pricing(path):
    if not os.path.exists(path):
        return pd.DataFrame()
    p = pd.read_csv(path)
    # Map ALL known sku_query variants (v5, v6, v7 scraper naming) to clean display names
    name_map = {
        # v7 names
        "Blink Outdoor 4 1080p 3 camera":              "Outdoor 4 (3-cam)",
        "Blink Video Doorbell":                        "Video Doorbell",
        "Blink Mini indoor camera 1080p":              "Mini 1080p",
        "Blink Mini 2K indoor camera":                 "Mini 2K+",
        "Blink Outdoor 2K wireless camera":            "Outdoor 2K+",
        "Blink Wired Floodlight Camera":               "Wired Floodlight",
        "Blink Outdoor 4 Floodlight Camera":           "Outdoor 4 Floodlight",
        "Blink Mini Pan-Tilt Camera":                  "Mini Pan-Tilt",
        # v5/v6 names (stale CSV)
        "Blink Outdoor 4 wireless smart security camera": "Outdoor 4 (3-cam)",
        "Blink Mini 2K plus indoor plug-in security camera": "Mini 2K+",
        "Blink Mini Pan Tilt rotating indoor camera":    "Mini Pan-Tilt",
        "Blink Outdoor 2K wireless security camera":     "Outdoor 2K+",
        "Blink Wired Floodlight Camera security":        "Wired Floodlight",
        "Blink Outdoor 4 Floodlight Camera battery":     "Outdoor 4 Floodlight",
    }
    p["sku_short"] = p["sku_query"].map(name_map).fillna(p["sku_query"])
    # Drop 5-cam SKU entirely
    p = p[~p["sku_query"].str.contains("5 camera system|5 cam", case=False, na=False)]
    # Inject missing SKUs that weren't scraped — with known Amazon prices
    SYNTHETIC_AMAZON = [
        {"sku_query": "Blink Mini indoor camera 1080p", "sku_short": "Mini 1080p",
         "segment": "Indoor Camera", "brand": "Blink", "retailer": "Amazon",
         "title": "Blink Mini - Compact indoor plug-in smart security camera, 1080p HD",
         "price": 14.99, "original_price": None, "ref_price": 14.99,
         "price_vs_amazon": 0.0, "pct_vs_amazon": 0.0,
         "in_stock": True, "delivery": "Prime", "link": "https://www.amazon.com/dp/B07X27VK3D",
         "fuzzy_score": 100, "matched_title": "", "fail_reason": "",
         "scraped_at": "2026-03-30 manual"},
    ]
    for row in SYNTHETIC_AMAZON:
        sku = row["sku_short"]
        ret = row["retailer"]
        # Only inject if this sku+retailer combo doesn't already exist
        already = ((p["sku_short"] == sku) & (p["retailer"] == ret)).any()
        if not already:
            p = pd.concat([p, pd.DataFrame([row])], ignore_index=True)
    # Recompute price_vs_amazon for all non-Amazon rows using live Amazon price
    amz_prices = p[p["retailer"]=="Amazon"].set_index("sku_short")["price"]
    for idx, row in p[p["retailer"]!="Amazon"].iterrows():
        amz = amz_prices.get(row["sku_short"])
        if amz:
            p.loc[idx, "price_vs_amazon"] = round(row["price"] - amz, 2)
            p.loc[idx, "pct_vs_amazon"]   = round((row["price"] - amz) / amz * 100, 1)
    return p

df_price = load_pricing(PRICING_PATH)

# ── Tab 3 data
TRENDS_PATH  = os.path.join(os.path.dirname(__file__), 'data', 'tab3_trends.json')
YOUTUBE_PATH = os.path.join(os.path.dirname(__file__), 'data', 'tab3_youtube.json')
REDDIT_PATH  = os.path.join(os.path.dirname(__file__), 'data', 'tab3_reddit.json')

@st.cache_data
def load_tab3():
    import json as _json
    out = {}
    for key, path in [("trends", TRENDS_PATH), ("youtube", YOUTUBE_PATH), ("reddit", REDDIT_PATH)]:
        if os.path.exists(path):
            with open(path) as f:
                out[key] = _json.load(f)
        else:
            out[key] = None
    return out

# ─────────────────────────────────────────────
# TOP BAR (outside tabs — always visible)
# ─────────────────────────────────────────────
st.markdown("""
<div class='amz-topbar'>
  <div class='amz-logo'>amazon<span>.</span></div>
  <div class='amz-title'>Blink &nbsp;·&nbsp; Home Security &nbsp;·&nbsp; Category Intelligence</div>
  <div class='amz-badge'>CATEGORY INTELLIGENCE · MARCH 2026</div>
</div>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# TABS
# ─────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs(["💰  Pricing & Availability", "📊  Amazon Deep Dive", "💬  Customer Talk", "📅  Sales Calendar"])

# ═══════════════════════════════════════════════════════════════
# TAB 1 — PRICING & AVAILABILITY
# ═══════════════════════════════════════════════════════════════
with tab1:
    RETAILERS_ORDER = ["Amazon", "Best Buy", "Home Depot", "Lowe's", "Target", "Walmart"]
    RETAILER_COLORS = {
        "Amazon":     "#FF9900",
        "Best Buy":   "#0046be",
        "Home Depot": "#f96302",
        "Lowe's":     "#004990",
        "Target":     "#cc0000",
        "Walmart":    "#0071ce",
    }
    SEG_ORDER = ["Indoor Camera", "Outdoor Camera", "Doorbell", "Floodlight"]

    if df_price.empty:
        st.warning("blink_pricing.csv not found. Run blink_pricing_scraper_v7.py first.")
    else:
        scraped_at = df_price["scraped_at"].iloc[0] if "scraped_at" in df_price.columns else "unknown"
        retailers_found = [r for r in RETAILERS_ORDER if r in df_price["retailer"].unique()]
        n_skus = df_price["sku_short"].nunique()

        # ── KPI row
        amz_df = df_price[df_price["retailer"]=="Amazon"]
        n_above = len(df_price[(df_price["retailer"]!="Amazon") & (df_price["price_vs_amazon"]>3)])
        n_below = len(df_price[(df_price["retailer"]!="Amazon") & (df_price["price_vs_amazon"]<-3)])
        max_gap = df_price[df_price["retailer"]!="Amazon"]["price_vs_amazon"].abs().max() if len(df_price)>0 else 0
        max_gap_sku = df_price.loc[df_price[df_price["retailer"]!="Amazon"]["price_vs_amazon"].abs().idxmax(), "sku_short"] if len(df_price) > len(amz_df) else "—"

        st.markdown(f"""
<div class='kpi-row'>
  <div class='kpi-card hl'>
    <div class='kpi-label'>SKUs Tracked</div>
    <div class='kpi-value'>{n_skus}</div>
    <div class='kpi-sub'>{len(retailers_found)} retailers · {scraped_at[:10]}</div>
  </div>
  <div class='kpi-card'>
    <div class='kpi-label'>Priced Higher Than Amazon</div>
    <div class='kpi-value' style='color:#e05252'>{n_above}</div>
    <div class='kpi-sub'>retailer × SKU combinations</div>
  </div>
  <div class='kpi-card'>
    <div class='kpi-label'>Priced Lower Than Amazon</div>
    <div class='kpi-value' style='color:#4a8a72'>{n_below}</div>
    <div class='kpi-sub'>retailer × SKU combinations</div>
  </div>
  <div class='kpi-card'>
    <div class='kpi-label'>Largest Price Gap</div>
    <div class='kpi-value'>${max_gap:.0f}</div>
    <div class='kpi-sub'>{max_gap_sku}</div>
  </div>
</div>
""", unsafe_allow_html=True)

        # ── Section 1: Price Matrix
        st.markdown("<div class='sec-hdr'>1 · Retail Price Matrix vs Amazon</div>", unsafe_allow_html=True)

        # Build pivot
        pivot = df_price.pivot_table(
            index="sku_short", columns="retailer", values="price", aggfunc="min"
        )
        # Add segment column for ordering
        seg_map = df_price.drop_duplicates("sku_short").set_index("sku_short")["segment"]
        pivot["_seg"] = seg_map
        pivot = pivot.sort_values(["_seg","_seg"], key=lambda x: x.map(
            {s: i for i, s in enumerate(SEG_ORDER)}
        ).fillna(99))
        pivot = pivot.drop(columns=["_seg"])

        # Amazon ref prices
        amz_prices = amz_df.set_index("sku_short")["price"] if len(amz_df) > 0 else pd.Series(dtype=float)

        # Build HTML table
        ret_cols = [r for r in RETAILERS_ORDER if r in pivot.columns]
        hdr_cells = "<th class='sku-col'>SKU</th>" +                     "".join(f"<th>{r}</th>" for r in ret_cols)

        rows_html = ""
        for sku, row in pivot.iterrows():
            amz_p = amz_prices.get(sku)
            seg   = seg_map.get(sku, "")
            cells = f"<td class='sku-name'><span class='seg-pill'>{seg}</span>{sku}</td>"
            for ret in ret_cols:
                price = row.get(ret)
                if pd.isna(price):
                    cells += "<td class='na'>—</td>"
                elif ret == "Amazon":
                    cells += f"<td class='amz'>${price:.2f}</td>"
                elif amz_p and not pd.isna(amz_p):
                    diff = price - amz_p
                    if diff > 3:
                        cells += f"<td class='higher'>${price:.2f} <small>(+${diff:.0f})</small></td>"
                    elif diff < -3:
                        cells += f"<td class='lower'>${price:.2f} <small>(-${abs(diff):.0f})</small></td>"
                    else:
                        cells += f"<td class='same'>${price:.2f}</td>"
                else:
                    cells += f"<td>${price:.2f}</td>"
            rows_html += f"<tr>{cells}</tr>"

        st.markdown(f"""
<table class='price-matrix-table'>
<tr>{hdr_cells}</tr>
{rows_html}
</table>
<br>
""", unsafe_allow_html=True)
        st.markdown("<div class='chart-note'>Orange = Amazon price (anchor) · Red = retailer charges more · Green = retailer cheaper · — = not carried or not matched</div>", unsafe_allow_html=True)

        # ── Section 2: Actionables
        st.markdown("<div class='sec-hdr'>2 · Actionables for Category Manager</div>", unsafe_allow_html=True)

        cola, colb = st.columns(2)

        with cola:
            # MAP violations — priced significantly above Amazon
            above = df_price[(df_price["retailer"]!="Amazon") & (df_price["price_vs_amazon"]>5)].copy()
            above = above.sort_values("price_vs_amazon", ascending=False)
            if len(above) > 0:
                items = "".join([
                    f"<li><strong>{r['sku_short']}</strong> @ {r['retailer']} — ${r['price']:.2f} (+${r['price_vs_amazon']:.0f} vs Amazon)</li>"
                    for _, r in above.iterrows()
                ])
                st.markdown(f"""
<div class='action-card alert'>
  <div class='action-title'>⚠ Potential MAP Violations ({len(above)} instances)</div>
  <div class='action-body'>Retailers pricing above Amazon — review MAP policy enforcement:<br><ul style='margin:6px 0 0 16px;padding:0'>{items}</ul></div>
</div>""", unsafe_allow_html=True)

            # SKUs not carried at key retailers
            missing_key = []
            for sku in df_price["sku_short"].unique():
                for ret in ["Best Buy", "Target"]:
                    if ret not in df_price[df_price["sku_short"]==sku]["retailer"].values:
                        missing_key.append(f"<li><strong>{sku}</strong> — not at {ret}</li>")
            if missing_key:
                st.markdown(f"""
<div class='action-card alert'>
  <div class='action-title'>📦 Distribution Gaps — Key Retailers</div>
  <div class='action-body'>SKUs missing from Best Buy or Target (high foot-traffic / gifting):<br><ul style='margin:6px 0 0 16px;padding:0'>{"".join(missing_key[:8])}</ul></div>
</div>""", unsafe_allow_html=True)

        with colb:
            # Below Amazon — investigate promo or grey market
            below = df_price[(df_price["retailer"]!="Amazon") & (df_price["price_vs_amazon"]<-5)].copy()
            below = below.sort_values("price_vs_amazon")
            if len(below) > 0:
                items_b = "".join([
                    f"<li><strong>{r['sku_short']}</strong> @ {r['retailer']} — ${r['price']:.2f} (-${abs(r['price_vs_amazon']):.0f} vs Amazon)</li>"
                    for _, r in below.iterrows()
                ])
                st.markdown(f"""
<div class='action-card'>
  <div class='action-title'>🔍 Priced Below Amazon ({len(below)} instances)</div>
  <div class='action-body'>Could be promotions, clearance, or grey market. Verify with retail partners:<br><ul style='margin:6px 0 0 16px;padding:0'>{items_b}</ul></div>
</div>""", unsafe_allow_html=True)

            # Best performers — matched at parity
            parity = df_price[(df_price["retailer"]!="Amazon") & (df_price["price_vs_amazon"].abs()<=3)].copy()
            if len(parity) > 0:
                ret_parity = parity.groupby("retailer").size().sort_values(ascending=False)
                items_p = "".join([f"<li><strong>{r}</strong> — {n} SKUs at price parity</li>" for r, n in ret_parity.items()])
                st.markdown(f"""
<div class='action-card ok'>
  <div class='action-title'>✓ Healthy Price Parity ({len(parity)} instances)</div>
  <div class='action-body'>Retailers within $3 of Amazon price — good channel alignment:<br><ul style='margin:6px 0 0 16px;padding:0'>{items_p}</ul></div>
</div>""", unsafe_allow_html=True)

    st.markdown("""
<div style='text-align:center;color:#2a3a4a;font-size:10px;font-family:DM Mono,monospace;padding:28px 0 8px 0;border-top:1px solid #161d27;margin-top:32px'>
Pricing & Availability · Blink Category Intelligence · March 2026 · Scraped via Serper + ScraperAPI
</div>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════
# TAB 2 — AMAZON DEEP DIVE
# ═══════════════════════════════════════════════════════════════
with tab2:

     # ─────────────────────────────────────────────
     # ASSUMPTIONS
    # ─────────────────────────────────────────────
    st.markdown(f"""
    <div class='assumption-bar'>
    <strong>Methodology</strong><br>
    · Revenue proxy = units sold (last 30 days) × price &nbsp;|&nbsp; Units from Amazon "bought in past month" badge (10K+ = 10,000)<br>
    · <strong>{imp_pct}% of SKUs</strong> missing units badge → imputed via segment-specific reviews × units ratio (corr 0.48–0.86); Accessories use segment median<br>
    · Scope: Outdoor Camera, Indoor Camera, Doorbell, Floodlight, System/Bundle &nbsp;|&nbsp; Data: Amazon US, March 29 2026
    </div>
    """, unsafe_allow_html=True)

    # ─────────────────────────────────────────────
    # KPI CARDS
    # ─────────────────────────────────────────────
    total_rev   = df_key['revenue_proxy'].sum()
    blink_rev   = df_key[df_key['brand']=='Blink']['revenue_proxy'].sum()
    ring_rev    = df_key[df_key['brand']=='Ring']['revenue_proxy'].sum()
    blink_share = blink_rev / total_rev * 100
    ring_share  = ring_rev  / total_rev * 100

    st.markdown(f"""
    <div class='kpi-row'>
      <div class='kpi-card'>
        <div class='kpi-label'>Est. Monthly Revenue</div>
        <div class='kpi-value'>${total_rev/1e6:.1f}M</div>
        <div class='kpi-sub'>proxy · 5 segments</div>
      </div>
      <div class='kpi-card'>
        <div class='kpi-label'>SKUs Analysed</div>
        <div class='kpi-value'>{len(df_key):,}</div>
        <div class='kpi-sub'>{df_key['brand'].nunique()} brands</div>
      </div>
      <div class='kpi-card hl'>
        <div class='kpi-label'>Blink Revenue Share</div>
        <div class='kpi-value'>{blink_share:.1f}%</div>
        <div class='kpi-sub'>of category rev proxy</div>
      </div>
      <div class='kpi-card'>
        <div class='kpi-label'>Ring Revenue Share</div>
        <div class='kpi-value'>{ring_share:.1f}%</div>
        <div class='kpi-sub'>dominant brand</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # ─────────────────────────────────────────────
    # CHART HELPER
    # ─────────────────────────────────────────────
    def apply_layout(fig, height=300, margin=None, xpad=1.35, **kwargs):
        """Single update_layout call — avoids all duplicate key errors.
        xpad: multiplier on xaxis max to give textposition=outside labels room (default 35% padding).
        Only applied to horizontal bar charts (orientation=h) where xaxis range not already set.
        """
        m = margin or dict(l=10, r=80, t=30, b=10)
        # Auto-pad xaxis range for horizontal bar charts so outside labels never clip
        if "xaxis" in kwargs and "range" not in kwargs.get("xaxis", {}):
            traces = fig.data
            if traces and hasattr(traces[0], "orientation") and traces[0].orientation == "h":
                import numpy as np
                all_x = []
                for t in traces:
                    if hasattr(t, "x") and t.x is not None:
                        all_x.extend([v for v in t.x if v is not None])
                if all_x:
                    xmax = max(all_x)
                    kwargs["xaxis"]["range"] = [0, xmax * xpad]
        fig.update_layout(
            **PBASE,
            height=height,
            margin=m,
            **kwargs,
        )
        return fig

    # ─────────────────────────────────────────────
    # ─────────────────────────────────────────────
    # 1 · REVENUE + VOLUME BY SEGMENT
    # ─────────────────────────────────────────────
    st.markdown("<div class='sec-hdr'>1 · Category Revenue & Volume by Segment</div>", unsafe_allow_html=True)

    rev_seg = df_key.groupby('segment')['revenue_proxy'].sum().sort_values(ascending=False)
    vol_seg = df_key.groupby('segment')['units_imputed'].sum().reindex(rev_seg.index)
    rev_seg_pct = rev_seg / rev_seg.sum() * 100
    vol_seg_pct = vol_seg / vol_seg.sum() * 100

    col1a, col1b = st.columns(2)
    with col1a:
        rev_plot = rev_seg.sort_values(ascending=True)
        fig1a = go.Figure(go.Bar(
            x=rev_plot.values, y=rev_plot.index, orientation='h',
            marker=dict(color=[SEG_COLORS.get(s,'#3a4a5a') for s in rev_plot.index], opacity=0.85),
            text=[f"  ${v/1e6:.1f}M  ({rev_seg_pct[s]:.0f}%)" for s,v in zip(rev_plot.index,rev_plot.values)],
            textposition='outside', textfont=dict(size=11,color='#9aaabb'),
            hovertemplate='%{y}<br>$%{x:,.0f}<extra></extra>',
        ))
        apply_layout(fig1a, height=230, margin=dict(l=10,r=150,t=30,b=10),
            title=dict(text='Revenue Proxy', font=dict(size=11,color='#7a8fa8'), x=0),
            xaxis=dict(showgrid=False, showticklabels=False, zeroline=False),
            yaxis=dict(showgrid=False, tickfont=dict(size=12,color='#c8d0dc')),
            showlegend=False, bargap=0.3,
        )
        st.plotly_chart(fig1a, use_container_width=True)

    with col1b:
        vol_plot = vol_seg.sort_values(ascending=True)
        fig1b = go.Figure(go.Bar(
            x=vol_plot.values, y=vol_plot.index, orientation='h',
            marker=dict(color=[SEG_COLORS.get(s,'#3a4a5a') for s in vol_plot.index], opacity=0.85),
            text=[f"  {v/1e3:.0f}K  ({vol_seg_pct[s]:.0f}%)" for s,v in zip(vol_plot.index,vol_plot.values)],
            textposition='outside', textfont=dict(size=11,color='#9aaabb'),
            hovertemplate='%{y}<br>%{x:,.0f} units<extra></extra>',
        ))
        apply_layout(fig1b, height=230, margin=dict(l=10,r=140,t=30,b=10),
            title=dict(text='Volume (Est. Units / Month)', font=dict(size=11,color='#7a8fa8'), x=0),
            xaxis=dict(showgrid=False, showticklabels=False, zeroline=False),
            yaxis=dict(showgrid=False, tickfont=dict(size=12,color='#c8d0dc')),
            showlegend=False, bargap=0.3,
        )
        st.plotly_chart(fig1b, use_container_width=True)
    st.markdown("<div class='chart-note'>Doorbell leads revenue (35%) but Outdoor Camera leads volume — higher units at lower ASP. Floodlight revenue outsizes its volume share, indicating premium pricing.</div>", unsafe_allow_html=True)

    # ─ 2 · BRAND REVENUE + VOLUME SHARE
    st.markdown("<div class='sec-hdr'>2 · Brand Revenue & Volume Share</div>", unsafe_allow_html=True)

    brand_rev = df_key.groupby('brand')['revenue_proxy'].sum().sort_values(ascending=False)
    brand_vol = df_key.groupby('brand')['units_imputed'].sum()
    # Use same top8 brands (by revenue) for both charts — consistent comparison
    top8 = brand_rev.head(8).index.tolist()
    other_rev = brand_rev[~brand_rev.index.isin(top8)].sum()
    # For volume: only show named brands — "Other" is dominated by no-name high-unit accessories
    # which would distort the volume chart; use same top8 brands
    br_rev_plot = pd.concat([brand_rev[top8], pd.Series({'Other': other_rev})]).sort_values(ascending=True)
    # Volume: only top8 brands (no Other — misleading due to no-name brand noise)
    br_vol_plot = brand_vol[top8].sort_values(ascending=True)
    br_rev_pct = br_rev_plot / br_rev_plot.sum() * 100
    br_vol_pct = br_vol_plot / br_vol_plot.sum() * 100

    col2a, col2b = st.columns(2)
    with col2a:
        fig2a = go.Figure(go.Bar(
            x=br_rev_plot.values, y=br_rev_plot.index, orientation='h',
            marker=dict(color=[BRAND_COLORS.get(b,'#3a4a5a') for b in br_rev_plot.index], opacity=0.85),
            text=[f"  ${v/1e6:.1f}M  ({br_rev_pct[b]:.1f}%)" for b,v in zip(br_rev_plot.index,br_rev_plot.values)],
            textposition='outside', textfont=dict(size=11,color='#9aaabb'),
            hovertemplate='%{y}<br>$%{x:,.0f}<extra></extra>',
        ))
        apply_layout(fig2a, height=310, margin=dict(l=10,r=160,t=30,b=10),
            title=dict(text='Revenue Share', font=dict(size=11,color='#7a8fa8'), x=0),
            xaxis=dict(showgrid=False, showticklabels=False, zeroline=False),
            yaxis=dict(showgrid=False, tickfont=dict(size=12,color='#c8d0dc')),
            showlegend=False, bargap=0.25,
        )
        st.plotly_chart(fig2a, use_container_width=True)

    with col2b:
        fig2b = go.Figure(go.Bar(
            x=br_vol_plot.values, y=br_vol_plot.index, orientation='h',
            marker=dict(color=[BRAND_COLORS.get(b,'#3a4a5a') for b in br_vol_plot.index], opacity=0.85),
            text=[f"  {v/1e3:.0f}K  ({v/br_vol_plot.sum()*100:.1f}%)" for b,v in zip(br_vol_plot.index,br_vol_plot.values)],
            textposition='outside', textfont=dict(size=11,color='#9aaabb'),
            hovertemplate='%{y}<br>%{x:,.0f} units<extra></extra>',
        ))
        apply_layout(fig2b, height=310, margin=dict(l=10,r=140,t=30,b=10),
            title=dict(text='Volume Share (Est. Units / Month)', font=dict(size=11,color='#7a8fa8'), x=0),
            xaxis=dict(showgrid=False, showticklabels=False, zeroline=False),
            yaxis=dict(showgrid=False, tickfont=dict(size=12,color='#c8d0dc')),
            showlegend=False, bargap=0.25,
        )
        st.plotly_chart(fig2b, use_container_width=True)

    blink_rev_sh = round(brand_rev['Blink']/brand_rev.sum()*100,1)
    blink_vol_sh = round(brand_vol['Blink']/br_vol_plot.sum()*100,1)
    ring_rev_sh  = round(brand_rev['Ring']/brand_rev.sum()*100,1)
    ring_vol_sh  = round(brand_vol['Ring']/br_vol_plot.sum()*100,1)
    st.markdown(f"<div class='chart-note'>Blink: {blink_rev_sh}% revenue share vs {blink_vol_sh}% volume share among named brands — higher volume-to-revenue ratio reflects lower ASP. Ring: {ring_rev_sh}% revenue vs {ring_vol_sh}% volume — premium pricing drives revenue outperformance. Volume chart shows named brands only (no-name brands excluded to avoid distortion).</div>", unsafe_allow_html=True)

    # ─ 3 · BRAND x SEGMENT HEATMAP
    st.markdown("<div class='sec-hdr'>3 · Brand × Segment Revenue Share</div>", unsafe_allow_html=True)

    hm_brands = ['Ring','Blink','Eufy','Wyze','SimpliSafe','TP-Link Tapo','Arlo']
    hm_segs   = ['Doorbell','Outdoor Camera','Floodlight','Indoor Camera','System/Bundle']
    z_vals, txt_vals = [], []
    for brand in hm_brands:
        rz, rt = [], []
        for seg in hm_segs:
            seg_tot = df_key[df_key['segment']==seg]['revenue_proxy'].sum()
            b_rev   = df_key[(df_key['brand']==brand)&(df_key['segment']==seg)]['revenue_proxy'].sum()
            pct     = round(b_rev/seg_tot*100,1) if seg_tot>0 else 0
            rz.append(pct); rt.append(f"{pct:.0f}%")
        z_vals.append(rz); txt_vals.append(rt)

    fig3 = go.Figure(go.Heatmap(
        z=z_vals, x=hm_segs, y=hm_brands,
        text=txt_vals, texttemplate="%{text}",
        textfont=dict(size=12,color='#e0e6ed'),
        colorscale=[[0,'#0d1117'],[0.15,'#161d27'],[0.4,'#1e2f1e'],[0.7,'#2a4a2a'],[1.0,'#FF9900']],
        showscale=False,
        hovertemplate='%{y} · %{x}<br>%{text} share<extra></extra>',
    ))
    apply_layout(fig3, height=280, margin=dict(l=10,r=10,t=40,b=10),
        xaxis=dict(side='top', tickfont=dict(size=12,color='#c8d0dc'), showgrid=False),
        yaxis=dict(tickfont=dict(size=13,color='#c8d0dc'), autorange='reversed', showgrid=False),
    )
    st.plotly_chart(fig3, use_container_width=True)

    blink_door_sh = round(df_key[(df_key['brand']=='Blink')&(df_key['segment']=='Doorbell')]['revenue_proxy'].sum() /
                           df_key[df_key['segment']=='Doorbell']['revenue_proxy'].sum()*100,1)
    ring_door_sh  = round(df_key[(df_key['brand']=='Ring')&(df_key['segment']=='Doorbell')]['revenue_proxy'].sum() /
                           df_key[df_key['segment']=='Doorbell']['revenue_proxy'].sum()*100,1)
    st.markdown(f"<div class='gap-alert'><strong>Doorbell gap:</strong> Blink holds {blink_door_sh}% of doorbell revenue (1 SKU, $35.99). Ring dominates at {ring_door_sh}% with 11 SKUs avg $172. Doorbell = 35% of category revenue.</div>", unsafe_allow_html=True)

    # ─ 4 · BLINK REVENUE BY SEGMENT
    st.markdown("<div class='sec-hdr'>4 · Blink Revenue by Segment</div>", unsafe_allow_html=True)

    blink_df  = df[df['brand']=='Blink'].copy()
    blink_seg = blink_df.groupby('segment')['revenue_proxy'].sum().reindex(KEY_SEGMENTS).fillna(0)
    blink_seg_pct = (blink_seg / blink_seg.sum() * 100).round(1)
    total_blink   = blink_seg.sum()

    col4a, col4b = st.columns([3,2])
    with col4a:
        bs_plot = blink_seg.sort_values(ascending=True)
        fig4a = go.Figure(go.Bar(
            x=bs_plot.values, y=bs_plot.index, orientation='h',
            marker=dict(color=[SEG_COLORS.get(s,'#3a4a5a') for s in bs_plot.index], opacity=0.85),
            text=[f"  ${v/1e3:.0f}K  ({blink_seg_pct[s]:.0f}%)" for s,v in zip(bs_plot.index,bs_plot.values)],
            textposition='outside', textfont=dict(size=12,color='#9aaabb'),
            hovertemplate='%{y}<br>$%{x:,.0f}<extra></extra>',
        ))
        apply_layout(fig4a, height=220, margin=dict(l=10,r=150,t=20,b=10),
            xaxis=dict(showgrid=False, showticklabels=False, zeroline=False),
            yaxis=dict(showgrid=False, tickfont=dict(size=13,color='#c8d0dc')),
            showlegend=False, bargap=0.3,
        )
        st.plotly_chart(fig4a, use_container_width=True)

    with col4b:
        non_zero = blink_seg[blink_seg>0]
        fig4b = go.Figure(go.Pie(
            labels=non_zero.index, values=non_zero.values,
            marker=dict(colors=[SEG_COLORS.get(s,'#3a4a5a') for s in non_zero.index], line=dict(color='#0d1117',width=2)),
            textinfo='label+percent', textfont=dict(size=11,color='#c8d0dc'),
            hovertemplate='%{label}<br>$%{value:,.0f}<extra></extra>', hole=0.45,
        ))
        apply_layout(fig4b, height=220, margin=dict(l=5,r=5,t=10,b=10), showlegend=False)
        st.plotly_chart(fig4b, use_container_width=True)

    st.markdown(f"<div class='chart-note'>Blink total rev: ${total_blink/1e6:.2f}M · Outdoor Camera leads at {blink_seg_pct.get('Outdoor Camera',0):.0f}%, Doorbell only {blink_seg_pct.get('Doorbell',0):.0f}% vs 35% category share.</div>", unsafe_allow_html=True)

    # ─ 5 · BLINK SKUs — sorted top to bottom by revenue
    st.markdown("<div class='sec-hdr'>5 · Blink SKUs by Revenue Proxy</div>", unsafe_allow_html=True)

    # ascending=True: highest revenue = last item = renders at TOP of horizontal bar
    blink_plot = blink_df.sort_values('revenue_proxy', ascending=True).copy()
    blink_plot['label'] = blink_plot.apply(
        lambda r: (str(r['title'])[:38]+'…' if len(str(r['title']))>38 else str(r['title'])) +
                  f" (${r['price']:.0f})",  # price suffix makes every label unique
        axis=1
    )
    blink_plot['info']  = blink_plot.apply(lambda r: f"${r['price']:.0f} · {r['units_sold_badge'] or 'est.'} · {r['rating']:.1f}★", axis=1)

    # Single trace preserves global sort order — multi-trace breaks it
    fig5 = go.Figure(go.Bar(
        x=blink_plot['revenue_proxy'],
        y=blink_plot['label'],
        orientation='h',
        marker=dict(
            color=[SEG_COLORS.get(s,'#3a4a5a') for s in blink_plot['segment']],
            opacity=0.85,
        ),
        customdata=blink_plot[['price','rating','units_sold_badge','segment']].values,
        hovertemplate='<b>%{y}</b><br>Rev: $%{x:,.0f}<br>$%{customdata[0]:.0f} · %{customdata[2]} · %{customdata[1]:.1f}★ · %{customdata[3]}<extra></extra>',
        showlegend=False,
    ))
    # Dummy traces for legend only
    for seg in blink_plot['segment'].unique():
        fig5.add_trace(go.Bar(
            x=[None], y=[None], orientation='h', name=seg,
            marker=dict(color=SEG_COLORS.get(seg,'#3a4a5a'), opacity=0.85),
        ))
    max_rev = blink_plot['revenue_proxy'].max()
    apply_layout(fig5, height=320, margin=dict(l=10,r=30,t=20,b=10),
        xaxis=dict(showgrid=False, showticklabels=False, zeroline=False, range=[0, max_rev*1.08]),
        yaxis=dict(showgrid=False, tickfont=dict(size=11,color='#c8d0dc')),
        legend=dict(orientation='h',y=-0.08,x=0,font=dict(size=11),bgcolor='rgba(0,0,0,0)'),
        bargap=0.25,
    )
    col5a, col5b = st.columns([3, 2])
    with col5a:
        st.plotly_chart(fig5, use_container_width=True)

    with col5b:
        fig5p = go.Figure(go.Pie(
            labels=blink_plot["label"],
            values=blink_plot["revenue_proxy"],
            marker=dict(
                colors=[SEG_COLORS.get(s,"#3a4a5a") for s in blink_plot["segment"]],
                line=dict(color="#0d1117", width=2),
            ),
            textinfo="percent",
            textfont=dict(size=11, color="#e0e6ed"),
            hovertemplate="<b>%{label}</b><br>$%{value:,.0f}<br>%{percent}<extra></extra>",
            hole=0.4,
            sort=True,
        ))
        apply_layout(fig5p, height=320, margin=dict(l=5,r=5,t=20,b=30),
            showlegend=False,
        )
        st.plotly_chart(fig5p, use_container_width=True)

    st.markdown("<div class='chart-note'>Outdoor 4 3-cam bundle leads revenue. Mini drives unit volume at $27. Doorbell at $35.99 earns its place via 10K+ units/month.</div>", unsafe_allow_html=True)

    # ─ 6 · SKU HEALTH
    st.markdown("<div class='sec-hdr'>6 · Blink SKU Health</div>", unsafe_allow_html=True)

    blink_h = blink_df[['title','segment','price','rating','review_count','units_sold_badge','revenue_proxy']].copy()
    blink_h['short']        = blink_h['title'].apply(lambda x: str(x)[:52]+'…' if len(str(x))>52 else str(x))
    blink_h['flag_rating']  = blink_h['rating'] < 4.2
    blink_h['flag_reviews'] = blink_h['review_count'] < 5000
    blink_h['issues']       = blink_h.apply(lambda r:
        (' Low rating' if r['flag_rating'] else '')+(' Low reviews' if r['flag_reviews'] else ''), axis=1).str.strip()
    blink_h = blink_h.sort_values('revenue_proxy', ascending=False)

    colh1, colh2 = st.columns(2)
    with colh1:
        bh1 = blink_h.sort_values('rating', ascending=True)
        fig6a = go.Figure()
        for _, r in bh1.iterrows():
            fig6a.add_trace(go.Bar(
                x=[r['rating']], y=[r['short']], orientation='h',
                marker=dict(color='#e05252' if r['flag_rating'] else '#FF9900', opacity=0.85),
                text=[f"{r['rating']:.1f}★"], textposition='outside', textfont=dict(size=11,color='#9aaabb'),
                showlegend=False,
                hovertemplate=f"{r['short'][:40]}<br>Rating: {r['rating']}★<extra></extra>",
            ))
        fig6a.add_vline(x=4.2, line=dict(color='#e05252',width=1,dash='dash'))
        apply_layout(fig6a, height=310, margin=dict(l=10,r=50,t=30,b=10),
            title=dict(text='Rating (red = below 4.2)', font=dict(size=11,color='#7a8fa8'), x=0),
            xaxis=dict(showgrid=False, range=[3.5,5.0], tickfont=dict(size=11)),
            yaxis=dict(showgrid=False, tickfont=dict(size=10,color='#c8d0dc')),
            showlegend=False,
        )
        st.plotly_chart(fig6a, use_container_width=True)

    with colh2:
        bh2 = blink_h.sort_values('review_count', ascending=True)
        fig6b = go.Figure()
        for _, r in bh2.iterrows():
            fig6b.add_trace(go.Bar(
                x=[r['review_count']], y=[r['short']], orientation='h',
                marker=dict(color='#e05252' if r['flag_reviews'] else '#4a8a72', opacity=0.85),
                text=[f"{int(r['review_count']):,}"], textposition='outside', textfont=dict(size=11,color='#9aaabb'),
                showlegend=False,
                hovertemplate=f"{r['short'][:40]}<br>Reviews: {int(r['review_count']):,}<extra></extra>",
            ))
        fig6b.add_vline(x=5000, line=dict(color='#e05252',width=1,dash='dash'))
        apply_layout(fig6b, height=310, margin=dict(l=10,r=80,t=30,b=10),
            title=dict(text='Review Count (red = below 5K)', font=dict(size=11,color='#7a8fa8'), x=0),
            xaxis=dict(showgrid=False, showticklabels=False, zeroline=False),
            yaxis=dict(showgrid=False, tickfont=dict(size=10,color='#c8d0dc')),
            showlegend=False,
        )
        st.plotly_chart(fig6b, use_container_width=True)

    issues_skus = blink_h[blink_h['issues'] != '']
    if len(issues_skus) > 0:
        st.markdown("<div class='gap-alert'><strong>SKUs needing attention:</strong><br>" +
            "<br>".join([f"&nbsp;&nbsp;· <strong>{r['short'][:55]}</strong> — {r['issues']} ({r['rating']:.1f}★, {int(r['review_count']):,} reviews, ${r['price']})"
                         for _, r in issues_skus.iterrows()]) + "</div>", unsafe_allow_html=True)

    # ─ 7 · OUTDOOR CAMERA DEEP DIVE
    st.markdown("<div class='sec-hdr'>7 · Outdoor Camera Deep Dive</div>", unsafe_allow_html=True)

    out_df = df_key[df_key['segment']=='Outdoor Camera'].copy()
    MEANINGFUL = ['Wyze','Ring','Eufy','Arlo','TP-Link Tapo','Google','Reolink','SimpliSafe','Kasa Smart']

    col7a, col7b = st.columns(2)
    with col7a:
        out_brand = out_df.groupby('brand')['revenue_proxy'].sum().sort_values(ascending=False)
        top6_out  = out_brand.head(6)
        out_plot  = pd.concat([top6_out, pd.Series({'Other': out_brand.iloc[6:].sum()})]).sort_values(ascending=True)
        out_pct   = out_plot / out_plot.sum() * 100
        fig7a = go.Figure(go.Bar(
            x=out_plot.values, y=out_plot.index, orientation='h',
            marker=dict(color=[BRAND_COLORS.get(b,'#3a4a5a') for b in out_plot.index], opacity=0.85),
            text=[f"  ${v/1e3:.0f}K  ({out_pct[b]:.0f}%)" for b,v in zip(out_plot.index,out_plot.values)],
            textposition='outside', textfont=dict(size=11,color='#9aaabb'),
            hovertemplate='%{y}<br>$%{x:,.0f}<extra></extra>',
        ))
        apply_layout(fig7a, height=270, margin=dict(l=10,r=140,t=30,b=10),
            title=dict(text='Revenue Share · Outdoor Camera', font=dict(size=11,color='#7a8fa8'), x=0),
            xaxis=dict(showgrid=False, showticklabels=False, zeroline=False),
            yaxis=dict(showgrid=False, tickfont=dict(size=12,color='#c8d0dc')),
            showlegend=False, bargap=0.25,
        )
        st.plotly_chart(fig7a, use_container_width=True)

    with col7b:
        # Price bucket revenue — outdoor
        out_df2 = out_df.copy()
        out_df2["bucket"] = pd.cut(out_df2["price"], bins=[0,30,60,100,200,9999],
                                    labels=["<$30","$30-60","$60-100","$100-200","$200+"])
        bkt_rev = out_df2.groupby("bucket",observed=True)["revenue_proxy"].sum()
        bkt_pct = (bkt_rev / bkt_rev.sum() * 100).round(1)
        blink_bkts = set(out_df2[out_df2["brand"]=="Blink"]["bucket"].astype(str).tolist())
        bkt_colors = ["#FF9900" if str(b) in blink_bkts else "#3a4a5a" for b in bkt_rev.index]
        fig7b = go.Figure(go.Bar(
            x=list(bkt_rev.index), y=bkt_rev.values,
            marker=dict(color=bkt_colors, opacity=0.85),
            text=[f"{bkt_pct[b]:.0f}%" for b in bkt_rev.index],
            textposition="auto", textfont=dict(size=12,color="#e0e6ed"),
            hovertemplate="%{x}<br>$%{y:,.0f}<extra></extra>",
        ))
        ymax7 = bkt_rev.max()
        apply_layout(fig7b, height=270, margin=dict(l=5,r=10,t=30,b=10),
            title=dict(text="Revenue by Price Tier · Outdoor (orange = Blink)", font=dict(size=11,color="#7a8fa8"), x=0),
            xaxis=dict(showgrid=False, tickfont=dict(size=11,color="#c8d0dc")),
            yaxis=dict(showgrid=False, showticklabels=False, zeroline=False, range=[0, ymax7*1.25]),
            showlegend=False,
        )
        st.plotly_chart(fig7b, use_container_width=True)

    wyze_out_avg  = out_df[out_df["brand"]=="Wyze"]["price"].mean()
    blink_out_avg = out_df[out_df["brand"]=="Blink"]["price"].mean()
    blink_out_low = out_df[(out_df["brand"]=="Blink")&(out_df["rating"]<4.2)]

    # Top 8 outdoor table
    out_top8 = out_df.nlargest(8,"revenue_proxy")[["title","brand","price","rating","review_count","units_sold_badge","revenue_proxy"]].copy()
    tbl7 = "<table class=\'sku-table\'><tr><th>Top 8 · Outdoor Camera</th><th>Brand</th><th>Price</th><th>Rating</th><th>Reviews</th><th>Units Badge</th><th>Rev Proxy</th></tr>"
    for _, r in out_top8.iterrows():
        t = str(r["title"])[:52]+"…" if len(str(r["title"]))>52 else str(r["title"])
        badge = str(r["units_sold_badge"]) if pd.notna(r["units_sold_badge"]) else "est."
        hl = " style=\'color:#FF9900\'" if r["brand"]=="Blink" else ""
        tbl7 += f"<tr{hl}><td>{t}</td><td>{r['brand']}</td><td>${r['price']:.0f}</td><td>{r['rating']:.1f}★</td><td>{int(r['review_count']):,}</td><td>{badge}</td><td>${r['revenue_proxy']/1e3:.0f}K</td></tr>"
    tbl7 += "</table>"
    st.markdown(tbl7, unsafe_allow_html=True)

    blink_out_note = "Blink Outdoor 2K+ and Outdoor Floodlight Camera (3.9★) are rating risks." if len(blink_out_low)>0 else "All Blink outdoor SKUs above 4.2★."
    st.markdown(f"<div class=\'chart-note\'>Blink avg outdoor ${blink_out_avg:.0f} vs Wyze ${wyze_out_avg:.0f} — similar ASP but Wyze has 7 SKUs vs Blink 3, leads revenue 15.6% vs 14.7%. $30-60 and $100-200 each hold ~28% of outdoor revenue — Blink absent from $30-60 tier entirely. {blink_out_note}</div>", unsafe_allow_html=True)

    # ─ 8 · INDOOR CAMERA DEEP DIVE
    st.markdown("<div class='sec-hdr'>8 · Indoor Camera Deep Dive</div>", unsafe_allow_html=True)

    ind_df = df_key[df_key['segment']=='Indoor Camera'].copy()

    col8a, col8b = st.columns(2)
    with col8a:
        ind_brand = ind_df.groupby('brand')['revenue_proxy'].sum().sort_values(ascending=False)
        top6_ind  = ind_brand.head(6)
        ind_plot  = pd.concat([top6_ind, pd.Series({'Other': ind_brand.iloc[6:].sum()})]).sort_values(ascending=True)
        ind_pct   = ind_plot / ind_plot.sum() * 100
        fig8a = go.Figure(go.Bar(
            x=ind_plot.values, y=ind_plot.index, orientation='h',
            marker=dict(color=[BRAND_COLORS.get(b,'#3a4a5a') for b in ind_plot.index], opacity=0.85),
            text=[f"  ${v/1e3:.0f}K  ({ind_pct[b]:.0f}%)" for b,v in zip(ind_plot.index,ind_plot.values)],
            textposition='outside', textfont=dict(size=11,color='#9aaabb'),
            hovertemplate='%{y}<br>$%{x:,.0f}<extra></extra>',
        ))
        apply_layout(fig8a, height=270, margin=dict(l=10,r=140,t=30,b=10),
            title=dict(text='Revenue Share · Indoor Camera', font=dict(size=11,color='#7a8fa8'), x=0),
            xaxis=dict(showgrid=False, showticklabels=False, zeroline=False),
            yaxis=dict(showgrid=False, tickfont=dict(size=12,color='#c8d0dc')),
            showlegend=False, bargap=0.25,
        )
        st.plotly_chart(fig8a, use_container_width=True)

    with col8b:
        ind_df2 = ind_df.copy()
        ind_df2["bucket"] = pd.cut(ind_df2["price"], bins=[0,20,35,60,100,9999],
                                    labels=["<$20","$20-35","$35-60","$60-100","$100+"])
        ind_bkt_rev = ind_df2.groupby("bucket",observed=True)["revenue_proxy"].sum()
        ind_bkt_pct = (ind_bkt_rev / ind_bkt_rev.sum() * 100).round(1)
        blink_ind_bkts = set(ind_df2[ind_df2["brand"]=="Blink"]["bucket"].astype(str).tolist())
        ind_bkt_colors = ["#FF9900" if str(b) in blink_ind_bkts else "#3a4a5a" for b in ind_bkt_rev.index]
        fig8b = go.Figure(go.Bar(
            x=list(ind_bkt_rev.index), y=ind_bkt_rev.values,
            marker=dict(color=ind_bkt_colors, opacity=0.85),
            text=[f"{ind_bkt_pct[b]:.0f}%" for b in ind_bkt_rev.index],
            textposition="auto", textfont=dict(size=12,color="#e0e6ed"),
            hovertemplate="%{x}<br>$%{y:,.0f}<extra></extra>",
        ))
        ymax8 = ind_bkt_rev.max()
        apply_layout(fig8b, height=270, margin=dict(l=5,r=10,t=30,b=10),
            title=dict(text="Revenue by Price Tier · Indoor (orange = Blink)", font=dict(size=11,color="#7a8fa8"), x=0),
            xaxis=dict(showgrid=False, tickfont=dict(size=11,color="#c8d0dc")),
            yaxis=dict(showgrid=False, showticklabels=False, zeroline=False, range=[0, ymax8*1.25]),
            showlegend=False,
        )
        st.plotly_chart(fig8b, use_container_width=True)

    ring_ind_avg  = ind_df[ind_df["brand"]=="Ring"]["price"].mean()
    blink_ind_avg = ind_df[ind_df["brand"]=="Blink"]["price"].mean()

    ind_top8 = ind_df.nlargest(8,"revenue_proxy")[["title","brand","price","rating","review_count","units_sold_badge","revenue_proxy"]].copy()
    tbl8 = "<table class=\'sku-table\'><tr><th>Top 8 · Indoor Camera</th><th>Brand</th><th>Price</th><th>Rating</th><th>Reviews</th><th>Units Badge</th><th>Rev Proxy</th></tr>"
    for _, r in ind_top8.iterrows():
        t = str(r["title"])[:52]+"…" if len(str(r["title"]))>52 else str(r["title"])
        badge = str(r["units_sold_badge"]) if pd.notna(r["units_sold_badge"]) else "est."
        hl = " style=\'color:#FF9900\'" if r["brand"]=="Blink" else ""
        tbl8 += f"<tr{hl}><td>{t}</td><td>{r['brand']}</td><td>${r['price']:.0f}</td><td>{r['rating']:.1f}★</td><td>{int(r['review_count']):,}</td><td>{badge}</td><td>${r['revenue_proxy']/1e3:.0f}K</td></tr>"
    tbl8 += "</table>"
    st.markdown(tbl8, unsafe_allow_html=True)

    st.markdown(f"<div class=\'chart-note\'>Blink avg indoor ${blink_ind_avg:.0f} vs Ring ${ring_ind_avg:.0f} — Ring rates higher (4.6★ vs 4.4★). $20-35 and $35-60 tiers = 65% of indoor revenue. Blink Mini ($27) is well-positioned in the $20-35 bucket (32% of revenue), but Ring and Google dominate $35-60 (34%). TP-Link Tapo & Kasa Smart at $16 with 4.4★+ are price threats from below. Blink Mini 2K+ at 2,402 reviews vs 308K for original Mini — new SKU building traction.</div>", unsafe_allow_html=True)

    # ─ 9 · PRICE COMPETITION — NON-RING
    st.markdown("<div class='sec-hdr'>9 · Price Competition — Non-Ring Brands vs Blink</div>", unsafe_allow_html=True)
    st.markdown("<div class='chart-note' style='margin-bottom:12px'>Brands with 3+ SKUs or recognised names. Shows meaningful price pressure outside Ring.</div>", unsafe_allow_html=True)

    KNOWN_C = ['Wyze','Eufy','Arlo','TP-Link Tapo','SimpliSafe','Reolink','Kasa Smart','Google']
    excl_ring = df_key[df_key['brand']!='Ring'].copy()
    price_segs = ['Outdoor Camera','Indoor Camera','Doorbell','Floodlight']

    fig9 = go.Figure()
    for seg in price_segs:
        seg_df    = excl_ring[excl_ring['segment']==seg]
        blink_avg = seg_df[seg_df['brand']=='Blink']['price'].mean()
        if pd.isna(blink_avg): continue
        brand_stats = seg_df.groupby('brand').agg(avg_price=('price','mean'),sku_count=('asin','count')).reset_index()
        comp_seg = brand_stats[(brand_stats['brand'].isin(KNOWN_C))|(brand_stats['sku_count']>=3)]
        comp_seg = comp_seg[comp_seg['brand']!='Blink']
        fig9.add_trace(go.Scatter(
            x=[blink_avg], y=[seg], mode='markers',
            marker=dict(color='#FF9900',size=14,symbol='diamond'),
            name='Blink' if seg==price_segs[0] else '',
            showlegend=(seg==price_segs[0]),
            hovertemplate=f'Blink · {seg}<br>${blink_avg:.0f}<extra></extra>',
        ))
        for _, row in comp_seg.iterrows():
            color = '#e05252' if row['avg_price']<blink_avg else '#4a7fa8'
            fig9.add_trace(go.Scatter(
                x=[row['avg_price']], y=[seg], mode='markers+text',
                marker=dict(color=color,size=9,opacity=0.85),
                text=[row['brand']], textposition='top center',
                textfont=dict(size=9,color='#7a8fa8'),
                name='', showlegend=False,
                hovertemplate=f"{row['brand']} · {seg}<br>${row['avg_price']:.0f} ({row['sku_count']} SKUs)<extra></extra>",
            ))
    apply_layout(fig9, height=300, margin=dict(l=10,r=10,t=30,b=10),
        xaxis=dict(title=dict(text='Avg Price ($)',font=dict(size=10,color='#7a8fa8')),
                   showgrid=True, gridcolor='#1e2a3a', tickfont=dict(size=11,color='#c8d0dc')),
        yaxis=dict(showgrid=False, tickfont=dict(size=12,color='#c8d0dc')),
        showlegend=True,
        legend=dict(x=0.85,y=1,font=dict(size=11),bgcolor='rgba(0,0,0,0)'),
    )
    st.plotly_chart(fig9, use_container_width=True)
    st.markdown("<div class='chart-note'>Red = cheaper than Blink · Blue = more expensive · Orange diamond = Blink. Blink is already near-cheapest among named brands in Outdoor & Indoor. Doorbell: Wyze ($50) and Eufy ($68) are the real mid-market threats above Blink's $35.99.</div>", unsafe_allow_html=True)

    # ─ FOOTER
    st.markdown("""
    <div style='text-align:center;color:#2a3a4a;font-size:10px;font-family:DM Mono,monospace;padding:28px 0 8px 0;border-top:1px solid #161d27;margin-top:32px'>
    Amazon Deep Dive · Blink Category Intelligence · March 2026 · Scraped via ScraperAPI
    </div>
    """, unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════
# TAB 3 — CUSTOMER TALK
# ═══════════════════════════════════════════════════════════════
with tab3:
    import re as _re
    from datetime import datetime as _dt, timedelta as _td

    LABEL_COLORS  = {"blink_review":"#FF9900","blink_vs_ring":"#4a7fa8","blink_setup":"#4a8a72","blink_honest":"#7a6aaa"}
    LABEL_NAMES   = {"blink_review":"Review","blink_vs_ring":"vs Ring","blink_setup":"Setup","blink_honest":"Honest Review"}
    THREAD_COLORS = {"review":"#4a8a72","issues":"#e05252","vs_ring":"#4a7fa8","worth_it":"#FF9900","subscription":"#7a6aaa"}
    THREAD_NAMES  = {"review":"Review","issues":"Issues","vs_ring":"vs Ring","worth_it":"Worth It?","subscription":"Subscription"}

    tab3_data = load_tab3()

    def parse_date_str(s):
        """Parse Serper date strings like 'Nov 15, 2023' or 'Mar 2, 2024'"""
        if not s: return None
        s = str(s).strip()
        for fmt in ["%b %d, %Y", "%b %Y", "%Y-%m-%d"]:
            try: return _dt.strptime(s, fmt)
            except: pass
        # Try fixing truncated year like "Nov 2, 202" -> skip
        return None

    if all(v is None for v in tab3_data.values()):
        st.markdown("""
<div class='assumption-bar' style='border-left-color:#4a7fa8;margin-top:20px'>
<strong>Data not yet loaded</strong> — Run the scraper once to populate this tab:<br><br>
<code style='background:#0d1117;padding:4px 10px;border-radius:3px;color:#FF9900'>cd ~/Desktop/Blink_Dashboard &nbsp;&nbsp;&&nbsp;&nbsp; python tab3_scraper.py</code><br><br>
Collects: <strong>Google Trends</strong> · <strong>YouTube</strong> (last 2 years) · <strong>Reddit</strong> (last 1 year) &nbsp;·&nbsp; ~30 sec · ~15 Serper credits
</div>""", unsafe_allow_html=True)

    else:
        scraped_at_t3 = (tab3_data.get("trends") or tab3_data.get("youtube") or {}).get("scraped_at","unknown")
        st.markdown(f"<div class='assumption-bar'><strong>Customer Talk</strong> — search trends, YouTube signal, Reddit voice-of-customer &nbsp;·&nbsp; Scraped {scraped_at_t3[:10]} &nbsp;·&nbsp; Reddit: last 12 months · YouTube: last 2 years</div>", unsafe_allow_html=True)

        trends = tab3_data.get("trends", {}) or {}
        yt_data = tab3_data.get("youtube", {}) or {}
        reddit_data = tab3_data.get("reddit", {}) or {}

        # ── SIGNAL CARDS ROW
        monthly_change = trends.get("monthly_change", {})
        if monthly_change:
            blink_chg = monthly_change.get("Blink camera", 0)
            ring_chg  = monthly_change.get("Ring camera", 0)
            wyze_chg  = monthly_change.get("Wyze camera", 0)
            yt_count  = len(yt_data.get("videos", []))
            rd_count  = len(reddit_data.get("threads", []))
            chg_color = lambda v: "#4a8a72" if v > 0 else ("#e05252" if v < 0 else "#7a8fa8")
            chg_arrow = lambda v: "▲" if v > 0 else ("▼" if v < 0 else "—")
            st.markdown(f"""
<div class='kpi-row'>
  <div class='kpi-card hl'>
    <div class='kpi-label'>Blink Search · 30-day Change</div>
    <div class='kpi-value' style='color:{chg_color(blink_chg)}'>{chg_arrow(blink_chg)} {abs(blink_chg):.0f}%</div>
    <div class='kpi-sub'>vs prior 4 weeks</div>
  </div>
  <div class='kpi-card'>
    <div class='kpi-label'>Ring Search · 30-day Change</div>
    <div class='kpi-value' style='color:{chg_color(ring_chg)}'>{chg_arrow(ring_chg)} {abs(ring_chg):.0f}%</div>
    <div class='kpi-sub'>vs prior 4 weeks</div>
  </div>
  <div class='kpi-card'>
    <div class='kpi-label'>YouTube Videos Found</div>
    <div class='kpi-value'>{yt_count}</div>
    <div class='kpi-sub'>last 2 years</div>
  </div>
  <div class='kpi-card'>
    <div class='kpi-label'>Reddit Threads Found</div>
    <div class='kpi-value'>{rd_count}</div>
    <div class='kpi-sub'>last 12 months</div>
  </div>
</div>""", unsafe_allow_html=True)

        # ── 1. GOOGLE TRENDS
        st.markdown("<div class='sec-hdr'>1 · Search Interest — Blink vs Ring vs Wyze</div>", unsafe_allow_html=True)

        if trends:
            df_tr = pd.DataFrame(trends.get("interest_time", {}))
            df_tr.index = pd.to_datetime(df_tr.index)

            col_t1, col_t2, col_t3 = st.columns([3, 2, 2])

            with col_t1:
                fig_tr = go.Figure()
                for kw, color in {"Blink camera":"#FF9900","Ring camera":"#4a7fa8","Wyze camera":"#4a8a72"}.items():
                    if kw in df_tr.columns:
                        fig_tr.add_trace(go.Scatter(
                            x=df_tr.index, y=df_tr[kw], mode="lines",
                            name=kw.replace(" camera",""),
                            line=dict(color=color, width=2),
                            hovertemplate=f"{kw}<br>%{{x|%b %Y}}: %{{y}}<extra></extra>",
                        ))
                apply_layout(fig_tr, height=240, margin=dict(l=10,r=10,t=20,b=10),
                    xaxis=dict(showgrid=True,gridcolor="#1e2a3a",tickfont=dict(size=11,color="#c8d0dc")),
                    yaxis=dict(showgrid=True,gridcolor="#1e2a3a",tickfont=dict(size=11,color="#c8d0dc"),
                               title=dict(text="Score 0–100",font=dict(size=10,color="#7a8fa8"))),
                    legend=dict(orientation="h",y=-0.18,x=0,font=dict(size=11),bgcolor="rgba(0,0,0,0)"),
                )
                st.plotly_chart(fig_tr, use_container_width=True)
                st.markdown("<div class='chart-note'>Score = search interest relative to peak in period (100 = highest week, 50 = half as popular). Not absolute search volume — a brand at 40 could have more searches than one at 80 in a different niche.</div>", unsafe_allow_html=True)

            with col_t2:
                # Top states
                region = trends.get("interest_region",{})
                if region:
                    states = list(region.keys())[:8]
                    vals   = [region[s] for s in states]
                    fig_reg = go.Figure(go.Bar(
                        x=vals, y=states, orientation="h",
                        marker=dict(color="#FF9900",opacity=0.75),
                        text=[str(v) for v in vals],
                        textposition="outside",textfont=dict(size=11,color="#9aaabb"),
                        hovertemplate="%{y}<br>Score: %{x}<extra></extra>",
                    ))
                    apply_layout(fig_reg, height=260, margin=dict(l=10,r=45,t=30,b=10),
                        title=dict(text="Top States · Blink",font=dict(size=11,color="#7a8fa8"),x=0),
                        xaxis=dict(showgrid=False,showticklabels=False,zeroline=False),
                        yaxis=dict(showgrid=False,tickfont=dict(size=11,color="#c8d0dc"),autorange="reversed"),
                        showlegend=False,bargap=0.3,
                    )
                    st.plotly_chart(fig_reg, use_container_width=True)

            with col_t3:
                # Search category pie
                cats = trends.get("search_categories", {})
                if cats:
                    CAT_COLORS = {
                        "Setup/Install":   "#4a8a72",
                        "Review/Compare":  "#4a7fa8",
                        "Troubleshoot":    "#e05252",
                        "Subscription":    "#7a6aaa",
                        "Accessories":     "#a07040",
                        "Other":           "#3a4a5a",
                    }
                    fig_cat = go.Figure(go.Pie(
                        labels=list(cats.keys()),
                        values=list(cats.values()),
                        marker=dict(
                            colors=[CAT_COLORS.get(k,"#3a4a5a") for k in cats.keys()],
                            line=dict(color="#0d1117",width=2),
                        ),
                        textinfo="label+percent",
                        textfont=dict(size=10,color="#e0e6ed"),
                        hole=0.4,
                        hovertemplate="%{label}<br>%{percent}<extra></extra>",
                    ))
                    apply_layout(fig_cat, height=260, margin=dict(l=5,r=5,t=30,b=10),
                        title=dict(text="Why People Search Blink",font=dict(size=11,color="#7a8fa8"),x=0),
                        showlegend=False,
                    )
                    st.plotly_chart(fig_cat, use_container_width=True)

            col_r1, col_r2 = st.columns(2)
            with col_r1:
                top_q = trends.get("related_top",[])
                if top_q:
                    st.markdown("<div class='chart-note'><strong>Top related searches:</strong><br>" +
                        " &nbsp;·&nbsp; ".join(str(r.get("query","")) for r in top_q[:8]) +
                        "</div>", unsafe_allow_html=True)
            with col_r2:
                rising_q = trends.get("related_rising",[])
                if rising_q:
                    st.markdown("<div class='chart-note'><strong>Rising searches (gaining momentum):</strong><br>" +
                        " &nbsp;·&nbsp; ".join(str(r.get("query","")) for r in rising_q[:8]) +
                        "</div>", unsafe_allow_html=True)

        # ── 2. YOUTUBE
        st.markdown("<div class='sec-hdr'>2 · YouTube — Top Videos & Channels</div>", unsafe_allow_html=True)

        if yt_data:
            videos = yt_data.get("videos",[])

            # Filter to last 2 years
            cutoff_yt = _dt.now() - _td(days=730)
            filtered_vids = []
            for v in videos:
                d = parse_date_str(v.get("date",""))
                if d is None or d >= cutoff_yt:
                    filtered_vids.append(v)
            videos = filtered_vids

            # Key insight summary from titles + snippets
            all_text = " ".join([(v.get("title","") + " " + v.get("snippet","")).lower() for v in videos])
            insights = []
            if any(w in all_text for w in ["battery life","battery last","battery drain"]): insights.append("Battery life is a recurring discussion topic")
            if any(w in all_text for w in ["subscription","monthly fee","plan","free tier"]): insights.append("Subscription cost comes up frequently in reviews")
            if any(w in all_text for w in ["easy setup","simple setup","easy install"]): insights.append("Setup ease is highlighted as a positive")
            if any(w in all_text for w in ["motion detection","false alarm","sensitivity"]): insights.append("Motion detection sensitivity is discussed")
            if any(w in all_text for w in ["night vision","low light","dark"]): insights.append("Night vision performance is a comparison point")
            if any(w in all_text for w in ["ring","wyze","compare","vs ","versus"]): insights.append("Competitor comparisons (Ring/Wyze) are common")
            if insights:
                st.markdown("<div class='gap-alert' style='border-left-color:#4a7fa8'><strong>Key themes from YouTube content:</strong><br>" +
                    "<br>".join(f"&nbsp;&nbsp;· {i}" for i in insights) + "</div>", unsafe_allow_html=True)

            col_yverd, col_ytbl = st.columns([3, 2])

            with col_yverd:
                YT_THEME_SIGNALS = {
                    "Battery Life":     {"kw":["battery","battery life","battery lasts"],"pos":["incredible","amazing","great","lasts","long","2 year","18 month","excellent"],"neg":["drains","drain","fast","poor","short","dies","bad","faster than"]},
                    "Motion Detection": {"kw":["motion","detection","motion detection"],"pos":["works","accurate","reliable","good","great","catches","perfect"],"neg":["misses","missing","terrible","poor","false","unreliable","doesn't work","miss"]},
                    "Subscription":     {"kw":["subscription","monthly","fee","cloud storage"],"pos":["reasonable","worth","affordable","fair"],"neg":["annoying","expensive","frustrating","money grab","required","unnecessary","hate"]},
                    "Setup":            {"kw":["setup","install","installation"],"pos":["easy","simple","quick","straightforward","fast","minutes"],"neg":["difficult","complicated","confusing","hard","frustrating"]},
                    "Video/Night":      {"kw":["video quality","night vision","resolution","footage","2k","clarity"],"pos":["clear","great","excellent","sharp","impressive","crisp"],"neg":["poor","blurry","bad","grainy","disappointing","not great"]},
                    "Price/Value":      {"kw":["price","budget","value","affordable","worth it"],"pos":["great value","worth it","affordable","cheap","budget"],"neg":["overpriced","expensive","not worth","waste"]},
                    "App":              {"kw":["app","application","notification"],"pos":["works well","great app","easy","reliable"],"neg":["crash","crashes","broken","slow","buggy","terrible"]},
                    "vs Ring":          {"kw":["ring","vs ring","compared to ring"],"pos":["better than ring","prefer blink","blink wins","cheaper than ring"],"neg":["ring is better","switched to ring","prefer ring","ring wins"]},
                }
                YT_INSIGHT_T = {
                    ("Battery Life","praised"):    "Battery life is a standout strength — {n_pos}/{n} creators confirm the multi-year claim holds in real use.",
                    ("Battery Life","criticized"):  "Battery life underdelivers — {n_neg}/{n} creators say it drains significantly faster than the 2-year claim.",
                    ("Battery Life","mixed"):       "Battery life divides creators — {n_pos}/{n} praise it, {n_neg}/{n} say it drains faster than advertised.",
                    ("Motion Detection","praised"): "Motion detection is reliable — {n_pos}/{n} creators say it catches events accurately with few false alerts.",
                    ("Motion Detection","criticized"):"Motion detection is the top complaint — {n_neg}/{n} creators report frequent misses and false triggers.",
                    ("Motion Detection","mixed"):   "Motion detection is inconsistent — works for some, but {n_neg}/{n} creators report missed events.",
                    ("Subscription","praised"):     "Subscription pricing is considered fair by {n_pos}/{n} creators for the cloud storage offered.",
                    ("Subscription","criticized"):  "Subscription is a recurring frustration — {n_neg}/{n} creators call paying for basic cloud storage a dealbreaker.",
                    ("Setup","praised"):            "Setup is universally easy — {n_pos}/{n} creators say it takes minutes with no technical knowledge needed.",
                    ("Setup","criticized"):         "Setup causes friction — {n_neg}/{n} creators found the process confusing or time-consuming.",
                    ("Video/Night","praised"):      "Video and night vision get strong marks — {n_pos}/{n} creators call footage clear and sharp.",
                    ("Video/Night","criticized"):   "Video quality disappoints — {n_neg}/{n} creators say footage is grainy or below expectations at this price.",
                    ("Price/Value","praised"):      "Price/value is strong — {n_pos}/{n} creators explicitly recommend Blink as the best budget option.",
                    ("Price/Value","criticized"):   "Value perception is weak — {n_neg}/{n} creators feel the price isn't justified given the limitations.",
                    ("App","criticized"):           "The app is a weak point — {n_neg}/{n} creators mention crashes, slow notifications, or poor UX.",
                    ("vs Ring","praised"):          "In Ring comparisons, Blink wins — {n_pos}/{n} creators say Blink is good enough for most at a much lower price.",
                    ("vs Ring","criticized"):       "Ring comparisons hurt Blink — {n_neg}/{n} creators conclude Ring is worth the premium for better features.",
                }
                POSITIVE_W = ["great","love","easy","recommend","best","worth","amazing","good","solid","excellent","impressed","reliable","simple","affordable","perfect","clear","happy","fantastic"]
                NEGATIVE_W = ["bad","problem","issue","disappointing","avoid","worst","terrible","miss","crash","broken","poor","annoying","frustrating","switched","sucks","useless","not great"]

                transcript_coverage = sum(1 for v in videos if v.get("transcript"))
                classified = []
                for v in videos:
                    txt = (v.get("transcript","") or (v.get("title","")+" "+v.get("snippet",""))).lower()
                    p = sum(1 for w in POSITIVE_W if w in txt)
                    n = sum(1 for w in NEGATIVE_W if w in txt)
                    total = p+n or 1; ratio = p/total
                    if ratio > 0.60: sentiment,sc = "Positive","#4a8a72"
                    elif ratio > 0.38: sentiment,sc = "Mixed","#a07040"
                    else: sentiment,sc = "Negative","#e05252"
                    classified.append({**v,"sentiment":sentiment,"sent_color":sc,"p":p,"n":n})

                n_total = len(classified) or 1
                n_pos = sum(1 for v in classified if v["sentiment"]=="Positive")
                n_mix = sum(1 for v in classified if v["sentiment"]=="Mixed")
                n_neg = sum(1 for v in classified if v["sentiment"]=="Negative")
                if n_pos >= n_neg*2: ov_label,ov_color = "Mostly Positive","#4a8a72"
                elif n_neg >= n_pos*2: ov_label,ov_color = "Mostly Negative","#e05252"
                else: ov_label,ov_color = "Mixed","#a07040"

                theme_insights = []
                for theme, sig in YT_THEME_SIGNALS.items():
                    mentioned = [v for v in classified if any(kw in (v.get("transcript","") or v.get("title","")+" "+v.get("snippet","")).lower() for kw in sig["kw"])]
                    if not mentioned: continue
                    n = len(mentioned); pct = round(n/n_total*100)
                    n_pos_t = sum(1 for v in mentioned if any(w in (v.get("transcript","") or v.get("title","")+" "+v.get("snippet","")).lower() for w in sig["pos"]))
                    n_neg_t = sum(1 for v in mentioned if any(w in (v.get("transcript","") or v.get("title","")+" "+v.get("snippet","")).lower() for w in sig["neg"]))
                    if n_pos_t > n_neg_t*1.3: verdict,vc,vi = "praised","#4a8a72","✓"
                    elif n_neg_t > n_pos_t*1.3: verdict,vc,vi = "criticized","#e05252","✗"
                    else: verdict,vc,vi = "mixed","#a07040","~"
                    key = (theme,verdict)
                    sentence = YT_INSIGHT_T.get(key, f"{theme}: mentioned in {pct}% of videos ({n_pos_t} positive, {n_neg_t} critical).")
                    sentence = sentence.format(n=n,n_pos=n_pos_t,n_neg=n_neg_t,pct=pct)
                    theme_insights.append({"theme":theme,"pct":pct,"vc":vc,"vi":vi,"sentence":sentence})

                theme_insights.sort(key=lambda x:-x["pct"])
                insight_html = "".join(f"<div style='display:flex;gap:8px;padding:7px 0;border-bottom:1px solid #1e2a3a;align-items:flex-start'><span style='background:{i['vc']};color:#fff;font-size:9px;font-weight:700;padding:2px 6px;border-radius:2px;white-space:nowrap;margin-top:1px'>{i['vi']} {i['pct']}%</span><span style='font-size:11px;color:#c8d0dc;line-height:1.5'>{i['sentence']}</span></div>" for i in theme_insights)

                st.markdown(f"""<div style='background:#161d27;border:1px solid #1e2a3a;border-left:4px solid {ov_color};border-radius:5px;padding:14px 16px'><div style='display:flex;align-items:center;gap:10px;margin-bottom:10px'><span style='font-size:10px;text-transform:uppercase;letter-spacing:1.5px;color:#7a8fa8'>CREATOR VERDICT</span><span style='font-size:20px;font-weight:700;color:{ov_color}'>{ov_label}</span><div style='display:flex;gap:5px;margin-left:auto'><span style='background:#4a8a72;color:#fff;font-size:10px;font-weight:700;padding:2px 7px;border-radius:3px'>&#x25B2; {n_pos}</span><span style='background:#a07040;color:#fff;font-size:10px;font-weight:700;padding:2px 7px;border-radius:3px'>~ {n_mix}</span><span style='background:#e05252;color:#fff;font-size:10px;font-weight:700;padding:2px 7px;border-radius:3px'>&#x25BC; {n_neg}</span><span style='color:#3a4a5a;font-size:10px;padding:2px 4px'>{n_total} videos · {transcript_coverage} transcripts</span></div></div><div style='font-size:10px;font-weight:600;text-transform:uppercase;letter-spacing:1px;color:#7a8fa8;margin-bottom:4px'>WHAT CREATORS ARE SAYING</div>{insight_html}</div>""", unsafe_allow_html=True)

            with col_ytbl:
                tbl_rows=""
                for v in classified[:10]:
                    sc=v["sent_color"]; sent=v["sentiment"]
                    title=v.get("title","")[:46]+("..." if len(v.get("title",""))>46 else "")
                    ch=v.get("channel","")[:16]
                    d_obj=parse_date_str(v.get("date","")); date_str=d_obj.strftime("%b %Y") if d_obj else v.get("date","")[:7]
                    link=v.get("link",""); has_tr="[T] " if v.get("transcript") else ""
                    tbl_rows+=f"<tr><td style='white-space:nowrap'><span style='background:{sc};color:#fff;padding:1px 5px;border-radius:2px;font-size:9px;font-weight:700'>{sent}</span></td><td><a href='{link}' target='_blank' style='color:#c8d0dc;text-decoration:none;font-size:11px'>{has_tr}{title}</a></td><td style='color:#7a8fa8;font-size:10px;white-space:nowrap'>{ch}<br>{date_str}</td></tr>"
                st.markdown(f"<table class='sku-table' style='font-size:11px'><tr><th style='width:65px'>Verdict</th><th>Video</th><th>Ch/Date</th></tr>{tbl_rows}</table>",unsafe_allow_html=True)
        else:
            st.info("Run tab3_scraper.py to populate YouTube data.")

        # ── 3. REDDIT
        st.markdown("<div class='sec-hdr'>3 · Reddit — Voice of Customer</div>", unsafe_allow_html=True)

        if reddit_data:
            threads = reddit_data.get("threads",[])
            cutoff_rd = _dt.now() - _td(days=365)
            filtered_threads = [t for t in threads if (lambda d: d is None or d >= cutoff_rd)(parse_date_str(t.get("date","")))]
            threads = filtered_threads if filtered_threads else threads

            rd_insights_text = tab3_data.get("reddit",{}).get("key_insights","")
            if rd_insights_text:
                st.markdown("<div class='gap-alert' style='border-left-color:#7a6aaa'><strong>Key themes from Reddit:</strong><br>"+"<br>".join(f"&nbsp;&nbsp;· {i}" for i in rd_insights_text)+"</div>", unsafe_allow_html=True)

            RD_THEME_SIGNALS = {
                "Battery Life":     {"kw":["battery","battery life","two year","2 year"],"pos":["incredible","amazing","great","lasts","love the battery","confirmed"],"neg":["drains","drain","fast","poor","short","bad battery","doesn't last"]},
                "Motion Detection": {"kw":["motion","detection","alerts","trigger"],"pos":["works","accurate","reliable","good","catches","perfect"],"neg":["misses","missing","terrible","false","unreliable","doesn't detect","useless"]},
                "Subscription":     {"kw":["subscription","monthly","fee","cloud storage","plan"],"pos":["reasonable","worth it","fair","affordable"],"neg":["annoying","expensive","money grab","required","unnecessary","hate","ridiculous","greedy"]},
                "Setup":            {"kw":["setup","install","set up"],"pos":["easy","simple","quick","minutes","straightforward"],"neg":["difficult","complicated","confusing","hard","frustrating","pain"]},
                "Video/Night":      {"kw":["video quality","night vision","resolution","footage","2k"],"pos":["clear","great","sharp","impressive","good quality"],"neg":["poor","blurry","bad","grainy","disappointing"]},
                "Price/Value":      {"kw":["price","budget","value","affordable","worth","cheap"],"pos":["great value","worth it","affordable","best budget","cheap"],"neg":["overpriced","not worth","waste of money","too expensive"]},
                "Connectivity":     {"kw":["wifi","disconnect","offline","sync module","drops"],"pos":["stable","reliable","stays connected"],"neg":["disconnect","drops","offline","unreliable","keeps going offline","loses connection"]},
                "vs Ring":          {"kw":["ring","vs ring","compared to ring","switch"],"pos":["better than ring","prefer blink","blink wins","cheaper"],"neg":["ring is better","switched to ring","prefer ring","ring is worth it"]},
            }
            RD_INSIGHT_T = {
                ("Battery Life","praised"):    "Battery life is Blink's top selling point on Reddit — {n_pos}/{n} users confirm the multi-year claim in real-world use.",
                ("Battery Life","criticized"):  "Battery life is a common complaint — {n_neg}/{n} users say it doesn't last anywhere near the advertised duration.",
                ("Battery Life","mixed"):       "Battery life gets mixed reactions — {n_pos}/{n} happy with it, {n_neg}/{n} say it falls short of the 2-year claim.",
                ("Motion Detection","praised"): "Motion detection gets positive marks — {n_pos}/{n} users say alerts are reliable and accurate.",
                ("Motion Detection","criticized"):"Motion detection is the most criticized feature — {n_neg}/{n} users report missed events or constant false alerts.",
                ("Motion Detection","mixed"):   "Motion detection divides users — works reliably for some, frequently misses events for others ({n_neg}/{n} negative).",
                ("Subscription","praised"):     "Subscription cost is accepted by {n_pos}/{n} users as reasonable for cloud storage.",
                ("Subscription","criticized"):  "Subscription is a major pain point — {n_neg}/{n} users resent paying for what they consider a basic feature.",
                ("Setup","praised"):            "Setup is praised as painless — {n_pos}/{n} users say the process takes minutes with no expertise needed.",
                ("Setup","criticized"):         "Setup frustrates users — {n_neg}/{n} find it confusing or more complicated than expected.",
                ("Video/Night","praised"):      "Video and night vision earns praise — {n_pos}/{n} users are happy with footage clarity.",
                ("Video/Night","criticized"):   "Video quality disappoints — {n_neg}/{n} users say footage is grainy or below expectations.",
                ("Price/Value","praised"):      "Price/value is Blink's strongest card on Reddit — {n_pos}/{n} users recommend it as the best budget security camera.",
                ("Price/Value","criticized"):   "Value perception is low — {n_neg}/{n} users feel the limitations don't justify the price.",
                ("Connectivity","criticized"):  "Connectivity is a recurring issue — {n_neg}/{n} users report cameras going offline or dropping WiFi unexpectedly.",
                ("vs Ring","praised"):          "Blink wins Ring comparisons — {n_pos}/{n} users say Blink is good enough for most people at a much lower price.",
                ("vs Ring","criticized"):       "Ring comparisons favor Ring — {n_neg}/{n} users conclude Ring's premium is justified by better reliability.",
            }
            POS_W = ["great","love","easy","recommend","best","worth","amazing","good","solid","excellent","impressed","happy","reliable","simple","perfect","fantastic"]
            NEG_W = ["bad","problem","issue","disappointing","avoid","worst","terrible","miss","crash","broken","poor","annoying","frustrating","switched","sucks","useless","not great"]

            rd_classified = []
            for t in threads:
                txt = (t.get("title","")+" "+t.get("snippet","")).lower()
                p = sum(1 for w in POS_W if w in txt)
                n = sum(1 for w in NEG_W if w in txt)
                total = p+n or 1; ratio = p/total
                if ratio > 0.60: sentiment,sc = "Positive","#4a8a72"
                elif ratio > 0.38: sentiment,sc = "Mixed","#a07040"
                else: sentiment,sc = "Negative","#e05252"
                rd_classified.append({**t,"sentiment":sentiment,"sent_color":sc,"p":p,"n":n})

            rd_total = len(rd_classified) or 1
            rd_pos = sum(1 for t in rd_classified if t["sentiment"]=="Positive")
            rd_mix = sum(1 for t in rd_classified if t["sentiment"]=="Mixed")
            rd_neg = sum(1 for t in rd_classified if t["sentiment"]=="Negative")
            if rd_pos >= rd_neg*2: rd_label,rd_color = "Mostly Positive","#4a8a72"
            elif rd_neg >= rd_pos*2: rd_label,rd_color = "Mostly Negative","#e05252"
            else: rd_label,rd_color = "Mixed","#a07040"

            rd_insights = []
            for theme, sig in RD_THEME_SIGNALS.items():
                mentioned = [t for t in rd_classified if any(kw in (t.get("title","")+" "+t.get("snippet","")).lower() for kw in sig["kw"])]
                if not mentioned: continue
                n = len(mentioned); pct = round(n/rd_total*100)
                n_pos_t = sum(1 for t in mentioned if any(w in (t.get("title","")+" "+t.get("snippet","")).lower() for w in sig["pos"]))
                n_neg_t = sum(1 for t in mentioned if any(w in (t.get("title","")+" "+t.get("snippet","")).lower() for w in sig["neg"]))
                if n_pos_t > n_neg_t*1.3: verdict,vc,vi = "praised","#4a8a72","✓"
                elif n_neg_t > n_pos_t*1.3: verdict,vc,vi = "criticized","#e05252","✗"
                else: verdict,vc,vi = "mixed","#a07040","~"
                key = (theme,verdict)
                sentence = RD_INSIGHT_T.get(key, f"{theme}: {pct}% of threads ({n_pos_t} positive, {n_neg_t} critical).")
                sentence = sentence.format(n=n,n_pos=n_pos_t,n_neg=n_neg_t,pct=pct)
                rd_insights.append({"pct":pct,"vc":vc,"vi":vi,"sentence":sentence})

            rd_insights.sort(key=lambda x:-x["pct"])
            rd_html = "".join(f"<div style='display:flex;gap:8px;padding:7px 0;border-bottom:1px solid #1e2a3a;align-items:flex-start'><span style='background:{i['vc']};color:#fff;font-size:9px;font-weight:700;padding:2px 6px;border-radius:2px;white-space:nowrap;margin-top:1px'>{i['vi']} {i['pct']}%</span><span style='font-size:11px;color:#c8d0dc;line-height:1.5'>{i['sentence']}</span></div>" for i in rd_insights)

            col_rverd, col_rtbl = st.columns([3, 2])
            with col_rverd:
                st.markdown(f"""<div style='background:#161d27;border:1px solid #1e2a3a;border-left:4px solid {rd_color};border-radius:5px;padding:14px 16px'><div style='display:flex;align-items:center;gap:10px;margin-bottom:10px'><span style='font-size:10px;text-transform:uppercase;letter-spacing:1.5px;color:#7a8fa8'>REDDIT COMMUNITY VERDICT</span><span style='font-size:20px;font-weight:700;color:{rd_color}'>{rd_label}</span><div style='display:flex;gap:5px;margin-left:auto'><span style='background:#4a8a72;color:#fff;font-size:10px;font-weight:700;padding:2px 7px;border-radius:3px'>&#x25B2; {rd_pos}</span><span style='background:#a07040;color:#fff;font-size:10px;font-weight:700;padding:2px 7px;border-radius:3px'>~ {rd_mix}</span><span style='background:#e05252;color:#fff;font-size:10px;font-weight:700;padding:2px 7px;border-radius:3px'>&#x25BC; {rd_neg}</span><span style='color:#3a4a5a;font-size:10px;padding:2px 4px'>{rd_total} threads</span></div></div><div style='font-size:10px;font-weight:600;text-transform:uppercase;letter-spacing:1px;color:#7a8fa8;margin-bottom:4px'>WHAT USERS ARE SAYING</div>{rd_html}</div>""", unsafe_allow_html=True)

            with col_rtbl:
                tbl_rows=""
                for t in rd_classified[:12]:
                    sc=t["sent_color"]; sent=t["sentiment"]
                    title=t.get("title","")[:46]+("..." if len(t.get("title",""))>46 else "")
                    snippet=t.get("snippet","")[:80]+("..." if len(t.get("snippet",""))>80 else "")
                    link=t.get("link",""); sub=f"r/{t.get('subreddit','?')}"
                    d_obj=parse_date_str(t.get("date","")); date_str=d_obj.strftime("%b %Y") if d_obj else t.get("date","")[:7]
                    tbl_rows+=f"<tr><td style='white-space:nowrap'><span style='background:{sc};color:#fff;padding:1px 5px;border-radius:2px;font-size:9px;font-weight:700'>{sent}</span></td><td><a href='{link}' target='_blank' style='color:#c8d0dc;text-decoration:none;font-size:11px;font-weight:500'>{title}</a><div style='color:#7a8fa8;font-size:10px;margin-top:1px'>{snippet}</div></td><td style='color:#7a8fa8;font-size:10px;white-space:nowrap'>{sub}<br>{date_str}</td></tr>"
                st.markdown(f"<table class='sku-table' style='font-size:11px'><tr><th style='width:65px'>Verdict</th><th>Thread</th><th>Source</th></tr>{tbl_rows}</table>",unsafe_allow_html=True)
        else:
            st.info("Run tab3_scraper.py to populate Reddit data.")

    st.markdown("""<div style='text-align:center;color:#2a3a4a;font-size:10px;font-family:DM Mono,monospace;padding:28px 0 8px 0;border-top:1px solid #161d27;margin-top:32px'>Customer Talk · Blink Category Intelligence · March 2026 · Google Trends + Serper</div>""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════
# TAB 4 — SALES CALENDAR
# ═══════════════════════════════════════════════════════════════
with tab4:
    EVENTS = [
        {"month":"Apr","date":"Apr 2026",    "event":"Spring Home Refresh",          "type":"seasonal",   "priority":"medium","discount":"—",    "retailers":["Home Depot","Lowe's","Target","Amazon"],"skus":["Outdoor 4","Outdoor 2K+","Wired Floodlight"],"insight":"Home Depot/Lowe's peak season — outdoor cameras attach to home improvement projects. 'Smart home security' endcap placement opportunity. Confirm planogram position by Feb."},
        {"month":"Apr","date":"Apr 15 2026", "event":"Tax Refund Season Peak",       "type":"consumer",   "priority":"medium","discount":"10-15%","retailers":["Amazon","Walmart","Best Buy"],          "skus":["Outdoor 4 3-cam","Video Doorbell"],"insight":"Avg refund ~$3K. Consumers make deferred big-ticket purchases. Best Buy and Walmart see 15-20% lift in electronics. Run bundle promotions mid-April."},
        {"month":"May","date":"May 10 2026", "event":"Mother's Day",                "type":"gifting",    "priority":"medium","discount":"10-15%","retailers":["Amazon","Target","Walmart"],            "skus":["Mini Pan-Tilt","Mini 2K+","Video Doorbell"],"insight":"Indoor cameras as home safety gifts. Mini Pan-Tilt strong fit — 'keep an eye on mom' angle. Target and Amazon dominant; ensure gift-ready packaging."},
        {"month":"May","date":"May 25 2026", "event":"Memorial Day Weekend",         "type":"sale",       "priority":"high",  "discount":"20-25%","retailers":["All"],                                  "skus":["Outdoor 4","Outdoor 2K+","Floodlight"],"insight":"First major sale weekend of summer. Home security peaks as people travel. All retailers run dedicated events — confirm promotional calendar 6 weeks ahead."},
        {"month":"May","date":"May 2026",    "event":"Hurricane Prep Season",        "type":"seasonal",   "priority":"medium","discount":"—",    "retailers":["Home Depot","Lowe's","Walmart"],        "skus":["Wired Floodlight","Outdoor 4","Outdoor 2K+"],"insight":"Home Depot/Lowe's Gulf Coast and SE stores activate hurricane prep displays. Security cameras attach to generator/prep bundles — work with store ops team for placement."},
        {"month":"Jun","date":"Jun 15 2026", "event":"Father's Day",               "type":"gifting",    "priority":"high",  "discount":"15-20%","retailers":["Amazon","Best Buy","Home Depot","Target"],"skus":["Outdoor 4","Video Doorbell","Floodlight"],"insight":"Strongest gifting event for home security. Home Depot merchandises smart home for Father's Day. Best Buy runs 'gifts for dad' smart home section. Secure feature placement by April."},
        {"month":"Jun","date":"Jun 2026",    "event":"Summer Travel Season",        "type":"seasonal",   "priority":"medium","discount":"—",    "retailers":["Amazon","Walmart"],                     "skus":["Outdoor 4","Mini 2K+","Video Doorbell"],"insight":"'Peace of mind while away' messaging. Amazon search for 'home security camera' spikes 30%+ in June. Activate search ads and A+ content updates."},
        {"month":"Jul","date":"Jul 8-9 2026","event":"Amazon Prime Day",            "type":"major_sale", "priority":"critical","discount":"30-40%","retailers":["Amazon","Best Buy"],                  "skus":["All — focus on Outdoor 4 bundle + Doorbell"],"insight":"Single biggest Blink day on Amazon. Ring will compete directly. Best Buy price-matches same day. 3-cam bundle and Video Doorbell drive highest units. Plan inventory 10-12 weeks ahead. Lightning deal slots must be booked now."},
        {"month":"Jul","date":"Jul 4 2026",  "event":"July 4th Weekend",            "type":"sale",       "priority":"low",   "discount":"10-15%","retailers":["Walmart","Target","Amazon"],            "skus":["Outdoor 4","Outdoor 2K+","Floodlight"],"insight":"Smaller event (~15-20% discount norm). Relevant as people travel and host. Walmart and Target run 4th of July promotions — include Blink in smart home section."},
        {"month":"Aug","date":"Aug 2026",    "event":"Back to School / College",    "type":"seasonal",   "priority":"high",  "discount":"15-20%","retailers":["Amazon","Target","Walmart","Best Buy"],  "skus":["Mini 1080p","Mini 2K+","Mini Pan-Tilt"],"insight":"Strong indoor camera demand for dorms and first apartments. Target and Amazon dominant. $15-40 Mini lineup are impulse buys alongside back-to-school sets. Position as 'dorm security'."},
        {"month":"Aug","date":"Aug 2026",    "event":"Home Depot Late Summer Push", "type":"retail",     "priority":"medium","discount":"10-15%","retailers":["Home Depot","Lowe's"],                 "skus":["Outdoor 4","Floodlight"],"insight":"Home Depot 'Smart Home Summer' end-of-season push. Last chance for outdoor camera installation before fall. Floodlight camera fits 'outdoor lighting + security' bundle."},
        {"month":"Sep","date":"Sep 7 2026",  "event":"Labor Day Weekend",           "type":"sale",       "priority":"medium","discount":"20-25%","retailers":["All"],                                  "skus":["Outdoor 4","Video Doorbell","Floodlight"],"insight":"Second major sale weekend. Home improvement retailers push final outdoor projects. Bridge event between summer and holiday planning."},
        {"month":"Sep","date":"Sep 2026",    "event":"Fall Home Prep Season",       "type":"seasonal",   "priority":"medium","discount":"—",    "retailers":["Home Depot","Lowe's","Amazon"],         "skus":["Outdoor 4","Floodlight","Video Doorbell"],"insight":"Homeowners prepare for winter — lighting, security, weatherproofing. Floodlight camera fits 'outdoor security lighting' angle. Home Depot seasonal reset creates new planogram opportunities."},
        {"month":"Oct","date":"Oct 2026",    "event":"October Prime Day (expected)","type":"major_sale", "priority":"high",  "discount":"25-35%","retailers":["Amazon","Best Buy"],                    "skus":["All SKUs"],"insight":"Amazon ran a second Prime Day in Oct 2022-2025. Expected again Oct 2026. Best Buy price-matches within hours. Plan inventory now — this is a 6-month lead-time decision."},
        {"month":"Oct","date":"Oct 31 2026", "event":"Halloween / Porch Piracy Peak","type":"seasonal",  "priority":"medium","discount":"—",    "retailers":["Amazon","Walmart","Target"],             "skus":["Video Doorbell","Outdoor 4","Mini Pan-Tilt"],"insight":"Video doorbell demand spikes — monitoring trick-or-treaters and package theft. Porch piracy peaks Oct-Dec. Organic search lift for doorbell cameras. Run targeted digital ads."},
        {"month":"Nov","date":"Nov 27 2026", "event":"Black Friday",                "type":"major_sale", "priority":"critical","discount":"35-45%","retailers":["All"],                               "skus":["Outdoor 4 3-cam","Video Doorbell","System"],"insight":"Biggest event of year. All retailers compete. Blink bundles historically 35-45% off. Best Buy, Walmart, Home Depot feature smart home prominently. Ring will match — plan pricing by Aug. Retail displays need confirmation by Sep."},
        {"month":"Nov","date":"Nov 30 2026", "event":"Cyber Monday",               "type":"major_sale", "priority":"critical","discount":"30-40%","retailers":["Amazon","Best Buy","Walmart"],        "skus":["Full portfolio — Mini + Outdoor + Doorbell"],"insight":"Amazon dominates. Indoor cameras outperform vs Black Friday — online shoppers skew younger/renters. Blink Mini and 2K+ are strong performers. Ensure sufficient stock post-Black Friday."},
        {"month":"Nov","date":"Nov 1 2026",  "event":"Holiday Planogram Reset",    "type":"retail",     "priority":"high",  "discount":"—",    "retailers":["Home Depot","Lowe's","Best Buy"],      "skus":["Outdoor 4","Video Doorbell","Floodlight"],"insight":"Home Depot resets holiday planogram Nov 1. Smart home security gets dedicated endcap. Best Buy follows. Critical: confirm SKU mix, pricing, and display specs with buyers by Sep 1."},
        {"month":"Dec","date":"Dec 15-24 2026","event":"Holiday Gift Season Peak",  "type":"gifting",    "priority":"critical","discount":"20-30%","retailers":["All"],                              "skus":["Video Doorbell","Mini 2K+","Outdoor 4"],"insight":"Gifting peaks Dec 15-24. Video Doorbell and Mini 2K+ are top gift SKUs — accessible price, high perceived value. Amazon gift wrap + 'gift ideas' placement critical. Ensure stock through Dec 24."},
        {"month":"Dec","date":"Dec 26 2026", "event":"Post-Christmas Self-Purchase", "type":"consumer",  "priority":"medium","discount":"15-25%","retailers":["Amazon","Best Buy","Walmart"],        "skus":["Outdoor 4 3-cam","System/Bundle"],"insight":"Gift card redemptions + self-purchase surge. Consumers upgrade to higher-end SKUs. Amazon search spikes Dec 26-Jan 2. Keep bundles in stock — stockouts here are costly."},
    ]

    TYPE_COLORS = {
        "major_sale": "#e05252",
        "sale":       "#a07040",
        "gifting":    "#7a6aaa",
        "seasonal":   "#4a8a72",
        "consumer":   "#4a7fa8",
        "retail":     "#FF9900",
    }
    TYPE_LABELS = {
        "major_sale": "MAJOR SALE",
        "sale":       "SALE",
        "gifting":    "GIFTING",
        "seasonal":   "SEASONAL",
        "consumer":   "CONSUMER",
        "retail":     "RETAIL MOMENT",
    }
    PRIORITY_COLORS = {"critical":"#e05252","high":"#FF9900","medium":"#4a7fa8","low":"#3a4a5a"}
    RETAILER_COLORS = {
        "Amazon":"#FF9900","Best Buy":"#0046be","Home Depot":"#f96302",
        "Lowe's":"#004990","Target":"#cc0000","Walmart":"#0071ce","All":"#4a8a72",
    }
    MONTHS = ["Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]

    st.markdown(f"""<div class='assumption-bar'>
<strong>Sales Calendar</strong> — April to December 2026 &nbsp;·&nbsp; 20 key events &nbsp;·&nbsp; Online + offline retailer moments &nbsp;·&nbsp; SKU recommendations per event
</div>""", unsafe_allow_html=True)

    # ── KPI row
    n_critical = sum(1 for e in EVENTS if e["priority"]=="critical")
    n_major    = sum(1 for e in EVENTS if e["type"]=="major_sale")
    n_offline  = sum(1 for e in EVENTS if any(r in ["Home Depot","Lowe's","Best Buy"] for r in e["retailers"]))
    next_evt   = EVENTS[0]  # April is next
    st.markdown(f"""<div class='kpi-row'>
  <div class='kpi-card hl'><div class='kpi-label'>Critical Events</div><div class='kpi-value'>{n_critical}</div><div class='kpi-sub'>Prime Day · Black Friday · Cyber Monday · Holiday</div></div>
  <div class='kpi-card'><div class='kpi-label'>Major Sale Events</div><div class='kpi-value'>{n_major}</div><div class='kpi-sub'>35-45% discount range</div></div>
  <div class='kpi-card'><div class='kpi-label'>Offline Moments</div><div class='kpi-value'>{n_offline}</div><div class='kpi-sub'>Home Depot · Lowe's · Best Buy</div></div>
  <div class='kpi-card'><div class='kpi-label'>Events Tracked</div><div class='kpi-value'>{len(EVENTS)}</div><div class='kpi-sub'>Apr – Dec 2026</div></div>
</div>""", unsafe_allow_html=True)

# Section 1: Month-by-month timeline
    st.markdown("<div class='sec-hdr'>1 · 2026 Retail Calendar - April to December</div>", unsafe_allow_html=True)

    import re

    def get_week(date_str):
        """Extracts the first day found in the string and assigns it to a week column (1-4)."""
        parts = str(date_str).replace("2026", "").replace("-", " ").split()
        for p in parts:
            num_match = re.search(r'\b([1-9]|[12][0-9]|3[01])\b', p)
            if num_match:
                day = int(num_match.group(1))
                if day <= 7: return 1
                elif day <= 14: return 2
                elif day <= 21: return 3
                else: return 4
        return 0 # No specific day found (Month-long event)

    # Group events into our grid structure
    grid_data = {m: {1:[], 2:[], 3:[], 4:[], 0:[]} for m in MONTHS}
    for e in EVENTS:
        w = get_week(e["date"])
        if e["month"] in grid_data:
            grid_data[e["month"]][w].append(e)

    # Generate HTML Grid - strictly single-line strings to bypass Streamlit's Markdown parser quirks
    cal_html = "<style>.cal-grid { width: 100%; border-collapse: collapse; table-layout: fixed; margin-bottom: 12px; background: #0d1117; } .cal-grid th { background: #131921; color: #7a8fa8; text-transform: uppercase; font-size: 11px; padding: 12px 8px; border: 1px solid #1e2a3a; text-align: center; } .cal-grid td { border: 1px solid #1e2a3a; vertical-align: top; padding: 8px; } .cal-cell-bg { transition: background 0.2s; } .cal-cell-bg:hover { background: #161d27; }</style>"
    cal_html += "<table class='cal-grid'><tr><th style='width: 55px;'>Month</th>"
    cal_html += "<th>Week 1 <span style='font-size:9px;opacity:0.6;display:block;text-transform:none'>(1st - 7th)</span></th>"
    cal_html += "<th>Week 2 <span style='font-size:9px;opacity:0.6;display:block;text-transform:none'>(8th - 14th)</span></th>"
    cal_html += "<th>Week 3 <span style='font-size:9px;opacity:0.6;display:block;text-transform:none'>(15th - 21st)</span></th>"
    cal_html += "<th>Week 4 <span style='font-size:9px;opacity:0.6;display:block;text-transform:none'>(22nd+)</span></th></tr>"

    for m in MONTHS:
        cal_html += f"<tr><td style='background:#161d27; font-weight:700; color:#e0e6ed; text-align:center; vertical-align:middle; font-size:13px;'>{m}</td>"

        for w in [1, 2, 3, 4]:
            cal_html += "<td class='cal-cell-bg'>"
            cell_events = grid_data[m][w]
            
            # Add month-long/ongoing events to the top of Week 1
            if w == 1:
                cell_events = grid_data[m][0] + cell_events

            for e in cell_events:
                bg = TYPE_COLORS.get(e["type"], "#3a4a5a")
                crit_style = "border-left: 3px solid #fff;" if e["priority"] == "critical" else ""
                
                # Format dates cleanly for the single-line display
                display_date = ""
                date_no_year = e["date"].replace("2026", "").strip()
                # If the date string contains numbers (meaning it's not just a month name)
                if any(char.isdigit() for char in date_no_year):
                    display_date = f" <span style='font-weight:400; opacity:0.85; font-size:10px; margin-left:4px;'>({date_no_year.strip()})</span>"
                
                # Safely escape quotes so names like Lowe's don't break the HTML title attribute
                insight_safe = e["insight"].replace("'", "&#39;").replace('"', "&quot;")

                # Constructing the compact cell payload
                cal_html += f"<div style='background:{bg}; {crit_style} padding:5px 8px; border-radius:3px; margin-bottom:4px; box-shadow: 0 1px 2px rgba(0,0,0,0.3); cursor:default;' title='{insight_safe}'>"
                cal_html += f"<div style='font-weight:700; font-size:11px; color:#fff; line-height:1.2;'>{e['event']}{display_date}</div>"
                cal_html += "</div>"
                
            cal_html += "</td>"
        cal_html += "</tr>"
    cal_html += "</table>"

    # Build Legend
    legend_html = "<div style='display:flex; gap:14px; flex-wrap:wrap; margin-bottom:24px; font-size:10px;'>"
    for typ, label in TYPE_LABELS.items():
        color = TYPE_COLORS.get(typ, "#3a4a5a")
        legend_html += f"<div style='display:flex; align-items:center; gap:5px;'><div style='width:10px; height:10px; background:{color}; border-radius:2px;'></div><span style='color:#7a8fa8; font-weight:600;'>{label}</span></div>"
    legend_html += "<div style='display:flex; align-items:center; gap:5px; margin-left:auto;'><div style='width:3px; height:12px; background:#fff;'></div><span style='color:#c8d0dc; font-weight:600;'>CRITICAL EVENT</span></div></div>"

    st.markdown(cal_html + legend_html, unsafe_allow_html=True)
    
    # ── Section 2: Priority heat — discount depth by event
    st.markdown("<div class='sec-hdr'>2 · Discount Depth & Priority by Event</div>", unsafe_allow_html=True)

    # Sortable event table — critical/high first
    priority_order = {"critical":0,"high":1,"medium":2,"low":3}
    sorted_events = sorted(EVENTS, key=lambda e: priority_order.get(e["priority"],4))

    tbl_rows = ""
    for e in sorted_events:
        pc = PRIORITY_COLORS.get(e["priority"],"#3a4a5a")
        tc = TYPE_COLORS.get(e["type"],"#3a4a5a")
        tl = TYPE_LABELS.get(e["type"],"")
        retailer_pills = "".join(f"<span style='background:{RETAILER_COLORS.get(r,'#3a4a5a')};color:#fff;font-size:8px;font-weight:700;padding:1px 5px;border-radius:2px;margin-right:2px'>{r}</span>" for r in e["retailers"][:4])
        sku_str = " · ".join(e["skus"][:2])
        tbl_rows += f"""<tr>
<td style='white-space:nowrap'><span style='background:{pc};color:#fff;font-size:9px;font-weight:700;padding:2px 7px;border-radius:2px'>{e["priority"].upper()}</span></td>
<td style='color:#e0e6ed;font-weight:500'>{e["date"]}</td>
<td><span style='background:{tc};color:#fff;font-size:8px;font-weight:700;padding:1px 5px;border-radius:2px;margin-right:4px'>{tl}</span>{e["event"]}</td>
<td style='color:#FF9900;font-weight:600;white-space:nowrap'>{e["discount"]}</td>
<td>{retailer_pills}</td>
<td style='color:#7a8fa8;font-size:10px'>{sku_str}</td>
</tr>"""

    st.markdown(f"""<table class='sku-table'>
<tr><th>Priority</th><th>Date</th><th>Event</th><th>Discount</th><th>Retailers</th><th>Lead SKUs</th></tr>
{tbl_rows}
</table>""", unsafe_allow_html=True)

    # ── Section 3: Event deep dives — click to expand
    st.markdown("<div class='sec-hdr'>3 · Event Deep Dives — Insights & Actions</div>", unsafe_allow_html=True)

    # Group by priority — show critical first, then let user see all
    filter_options = ["All events", "Critical only", "High priority+", "Gifting moments", "Offline/Retail moments"]
    filter_sel = st.selectbox("Filter events:", filter_options, label_visibility="collapsed")

    def filter_events(sel, events):
        if sel == "Critical only":       return [e for e in events if e["priority"]=="critical"]
        if sel == "High priority+":      return [e for e in events if e["priority"] in ["critical","high"]]
        if sel == "Gifting moments":     return [e for e in events if e["type"]=="gifting"]
        if sel == "Offline/Retail moments": return [e for e in events if any(r in ["Home Depot","Lowe's","Best Buy"] for r in e["retailers"])]
        return events

    filtered = filter_events(filter_sel, EVENTS)

    for e in filtered:
        pc = PRIORITY_COLORS.get(e["priority"],"#3a4a5a")
        tc = TYPE_COLORS.get(e["type"],"#3a4a5a")
        tl = TYPE_LABELS.get(e["type"],"")
        retailer_pills = "".join(f"<span style='background:{RETAILER_COLORS.get(r,'#3a4a5a')};color:#fff;font-size:8px;font-weight:700;padding:1px 5px;border-radius:2px;margin-right:3px'>{r}</span>" for r in e["retailers"])
        sku_pills = "".join(f"<span style='background:#1e2a3a;color:#c8d0dc;font-size:9px;padding:2px 7px;border-radius:2px;margin-right:3px'>{s}</span>" for s in e["skus"])
        st.markdown(f"""<div style='background:#161d27;border:1px solid #1e2a3a;border-left:4px solid {pc};border-radius:5px;padding:12px 16px;margin-bottom:8px'>
<div style='display:flex;align-items:center;gap:8px;margin-bottom:8px'>
  <span style='background:{pc};color:#fff;font-size:9px;font-weight:700;padding:2px 7px;border-radius:2px'>{e["priority"].upper()}</span>
  <span style='background:{tc};color:#fff;font-size:8px;font-weight:700;padding:1px 5px;border-radius:2px'>{tl}</span>
  <span style='font-size:14px;font-weight:700;color:#e0e6ed'>{e["event"]}</span>
  <span style='color:#7a8fa8;font-size:11px;margin-left:4px'>{e["date"]}</span>
  <span style='color:#FF9900;font-weight:700;font-size:12px;margin-left:auto'>{e["discount"]}</span>
</div>
<div style='margin-bottom:8px'>{retailer_pills}</div>
<div style='font-size:11px;color:#c8d0dc;line-height:1.6;margin-bottom:8px'>{e["insight"]}</div>
<div style='font-size:10px;color:#7a8fa8;margin-bottom:4px;font-weight:600;text-transform:uppercase;letter-spacing:0.5px'>Lead SKUs</div>
<div>{sku_pills}</div>
</div>""", unsafe_allow_html=True)

    st.markdown("""<div style='text-align:center;color:#2a3a4a;font-size:10px;font-family:DM Mono,monospace;padding:28px 0 8px 0;border-top:1px solid #161d27;margin-top:32px'>Sales Calendar · Blink Category Intelligence · April–December 2026</div>""", unsafe_allow_html=True)
