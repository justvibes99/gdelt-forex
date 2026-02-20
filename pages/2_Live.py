"""
Live / Near-Realtime View

48-hour candlestick with 15m bars + GDELT sentiment bars + metric cards.
Auto-refreshes every 15 minutes when enabled.
"""

import time
from datetime import date, timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv
from plotly.subplots import make_subplots

load_dotenv()

from config import PAIRS
from data.forex import fetch_intraday_yfinance
from data.gdelt import fetch_pair_sentiment

st.set_page_config(
    page_title="Live View — GDELT × Forex",
    page_icon="⚡",
    layout="wide",
)

st.title("⚡ Live / Near-Realtime")
st.caption("15-minute candlestick bars + GDELT daily sentiment. GDELT has ~2h publishing lag.")

st.warning(
    "⚠️ **GDELT sentiment has ~2 hour lag.** Today's score may be incomplete or missing.",
    icon="⏰",
)


# ── Cached data loaders ───────────────────────────────────────────────────────

@st.cache_data(ttl=15 * 60, show_spinner=False)
def load_intraday(yf_ticker: str, lookback_hours: int):
    return fetch_intraday_yfinance(yf_ticker, lookback_hours=lookback_hours)


@st.cache_data(ttl=15 * 60, show_spinner=False)
def load_recent_sentiment(base_codes: tuple, quote_codes: tuple):
    end = date.today()
    start = end - timedelta(days=4)  # a few extra days to ensure we get recent data
    return fetch_pair_sentiment(
        base_codes=list(base_codes),
        quote_codes=list(quote_codes),
        start_date=str(start),
        end_date=str(end),
    )


# ── Sidebar controls ──────────────────────────────────────────────────────────

with st.sidebar:
    st.header("Settings")

    pair_name = st.selectbox("Currency Pair", list(PAIRS.keys()))
    pair = PAIRS[pair_name]

    lookback = st.radio("Lookback window", ["24h", "48h"], index=1)
    lookback_hours = 24 if lookback == "24h" else 48

    auto_refresh = st.checkbox("Auto-refresh every 15 min", value=False)

    fetch_button = st.button("Fetch Data", type="primary", use_container_width=True)

    st.divider()
    st.caption("Price: Yahoo Finance (15m bars)")
    st.caption("Sentiment: GDELT DOC API (~2h lag)")
    st.caption("Cache TTL: 15 minutes")


# ── Main content ──────────────────────────────────────────────────────────────

if fetch_button or auto_refresh:
    with st.spinner("Fetching intraday price data..."):
        try:
            intraday_df = load_intraday(pair["yf_ticker"], lookback_hours)
        except Exception as e:
            st.error(f"Yahoo Finance fetch failed: {e}")
            st.stop()

    with st.spinner("Fetching recent GDELT sentiment..."):
        try:
            sentiment_df = load_recent_sentiment(
                base_codes=tuple(pair["gdelt_base"]),
                quote_codes=tuple(pair["gdelt_quote"]),
            )
        except Exception as e:
            st.error(f"GDELT fetch failed: {e}")
            st.stop()

    if intraday_df.empty:
        st.error("No intraday price data returned from Yahoo Finance.")
        st.stop()

    # ── Metric cards ───────────────────────────────────────────────────────────

    current_price = intraday_df["close"].iloc[-1]
    price_24h_ago = intraday_df["close"].iloc[max(0, len(intraday_df) - 96)]  # ~24h = 96 × 15m bars
    change_24h_pct = ((current_price - price_24h_ago) / price_24h_ago) * 100

    base_tone = sentiment_df["base_tone"].iloc[-1] if not sentiment_df.empty else float("nan")
    quote_tone = sentiment_df["quote_tone"].iloc[-1] if not sentiment_df.empty else float("nan")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Current Price", f"{current_price:.5f}")
    m2.metric("24h Change", f"{change_24h_pct:+.3f}%", delta=f"{change_24h_pct:.3f}%")
    m3.metric(
        f"Base Tone ({', '.join(pair['gdelt_base'])})",
        f"{base_tone:.2f}" if not pd.isna(base_tone) else "N/A",
    )
    m4.metric(
        f"Quote Tone ({', '.join(pair['gdelt_quote'])})",
        f"{quote_tone:.2f}" if not pd.isna(quote_tone) else "N/A",
    )

    # ── Charts ─────────────────────────────────────────────────────────────────

    has_sentiment = not sentiment_df.empty

    if has_sentiment:
        fig = make_subplots(
            rows=2, cols=1,
            shared_xaxes=False,
            subplot_titles=[
                f"{pair_name} — {lookback} Candlestick (15m bars)",
                "Daily GDELT Sentiment Differential",
            ],
            vertical_spacing=0.12,
            row_heights=[0.65, 0.35],
        )
    else:
        fig = make_subplots(rows=1, cols=1)

    # Candlestick
    fig.add_trace(
        go.Candlestick(
            x=intraday_df.index,
            open=intraday_df["open"],
            high=intraday_df["high"],
            low=intraday_df["low"],
            close=intraday_df["close"],
            name=pair_name,
            increasing_line_color="#16a34a",
            decreasing_line_color="#dc2626",
        ),
        row=1, col=1,
    )

    # Sentiment bars
    if has_sentiment:
        sentiment_colors = [
            "#16a34a" if v >= 0 else "#dc2626"
            for v in sentiment_df["sentiment_diff"]
        ]
        fig.add_trace(
            go.Bar(
                x=sentiment_df.index,
                y=sentiment_df["sentiment_diff"],
                name="Sentiment diff",
                marker_color=sentiment_colors,
                hovertemplate="%{x|%Y-%m-%d}<br>Diff: %{y:.3f}<extra></extra>",
            ),
            row=2, col=1,
        )
        fig.add_hline(y=0, line_dash="dash", line_color="gray", row=2, col=1)

    fig.update_layout(
        height=600,
        showlegend=False,
        hovermode="x unified",
        xaxis_rangeslider_visible=False,
    )
    fig.update_xaxes(type="date")

    st.plotly_chart(fig, use_container_width=True)

    # ── Last updated timestamp ─────────────────────────────────────────────────

    st.caption(f"Data fetched at {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')} local time")

    # ── Auto-refresh ───────────────────────────────────────────────────────────

    if auto_refresh:
        st.info("Auto-refresh enabled. Next refresh in 15 minutes.")
        time.sleep(900)
        st.rerun()

else:
    st.info("Select a pair in the sidebar and click **Fetch Data** to load the live view.")
    st.markdown("""
    ### What this page shows
    - **Candlestick chart**: 15-minute OHLCV bars from Yahoo Finance (last 24h or 48h)
    - **Sentiment bars**: Daily GDELT sentiment differential (base tone − quote tone)
    - **Metric cards**: Current price, 24h change, base/quote tone scores
    - **Auto-refresh**: Re-fetches every 15 minutes (cache TTL: 15 min)

    Note: GDELT data has approximately a 2-hour publishing lag, so today's sentiment
    score may be incomplete or absent.
    """)
