"""
GDELT × Forex Sentiment Webapp — Landing Page

Run with:
  streamlit run Home.py
"""

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="GDELT × Forex Sentiment",
    page_icon="📰",
    layout="wide",
)

st.title("📰 GDELT × Forex Sentiment")
st.caption("Global news sentiment vs currency markets — powered by GDELT DOC API & FRED")

st.markdown("---")

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("### 📊 Historical Analysis")
    st.markdown(
        "Deep-dive into a single currency pair over a custom date range. "
        "Includes lag correlation sweep, rolling correlation, Granger causality, "
        "and macro event annotations."
    )
    st.page_link("pages/1_Historical.py", label="Open Historical Analysis →")

with col2:
    st.markdown("### ⚡ Live / Near-Realtime")
    st.markdown(
        "48-hour candlestick chart with 15-minute bars alongside the latest GDELT "
        "sentiment scores. Auto-refreshes every 15 minutes. Note: GDELT has ~2h lag."
    )
    st.page_link("pages/2_Live.py", label="Open Live View →")

with col3:
    st.markdown("### 🔀 Multi-Pair Comparison")
    st.markdown(
        "Compare 2–4 currency pairs side by side with normalized price tracks "
        "and optional sentiment overlays. Global macro event vlines included."
    )
    st.page_link("pages/3_Compare.py", label="Open Comparison →")

st.markdown("---")

st.subheader("Data Sources")

src_col1, src_col2 = st.columns(2)

with src_col1:
    st.markdown("""
**GDELT DOC API v2** (free, no auth)
- Global Knowledge Graph daily tone scores
- Filtered by FIPS source country code
- HTTP endpoint (SSL issues with HTTPS on some networks)
- ~2 hour publishing lag for same-day data
- URL: `http://api.gdeltproject.org/api/v2/doc/doc`
""")

with src_col2:
    st.markdown("""
**FRED (Federal Reserve Economic Data)**
- Daily exchange rates (business days only)
- Free API key required: [fred.stlouisfed.org](https://fred.stlouisfed.org)
- Set `FRED_API_KEY` in `.env`

**Yahoo Finance (yfinance)**
- 15-minute intraday OHLCV bars
- No API key required
- Up to 60 days of intraday history
""")

st.markdown("---")

st.subheader("Covered Pairs")

pairs_data = {
    "Pair": ["EUR/USD", "GBP/USD", "USD/JPY", "USD/CNY", "AUD/USD"],
    "FRED Series": ["DEXUSEU", "DEXUSUK", "DEXJPUS", "DEXCHUS", "DEXUSAL"],
    "GDELT Base (FIPS)": ["GM, FR, IT, SP, NL", "UK", "US", "US", "AS"],
    "GDELT Quote (FIPS)": ["US", "US", "JA", "CH", "US"],
}

import pandas as pd
st.dataframe(pd.DataFrame(pairs_data), use_container_width=True, hide_index=True)
