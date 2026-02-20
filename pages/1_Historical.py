"""
Historical Analysis — GDELT Sentiment × Forex Markets

Deep-dive into a single currency pair: lag correlation, rolling correlation,
Granger causality, and curated macro event annotations.
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv
from plotly.subplots import make_subplots

load_dotenv()

from analysis.granger import run_granger_tests
from analysis.pipeline import align_and_merge, compute_rolling_correlation, lag_correlation_sweep
from config import GRANGER_MAX_LAG, LAG_RANGE, PAIRS
from data.events import get_events_for_pair
from data.forex import fetch_forex
from data.gdelt import fetch_pair_sentiment
from utils.charts import add_event_annotations

st.set_page_config(
    page_title="Historical Analysis — GDELT × Forex",
    page_icon="📊",
    layout="wide",
)

st.title("📊 Historical Sentiment Analysis")
st.caption("GDELT Global Knowledge Graph tone scores vs FRED daily exchange rates")


# ── Cached data loaders ───────────────────────────────────────────────────────

@st.cache_data(ttl=4 * 3600, show_spinner=False)
def load_gdelt(base_codes: tuple, quote_codes: tuple, start_date: str, end_date: str):
    return fetch_pair_sentiment(
        base_codes=list(base_codes),
        quote_codes=list(quote_codes),
        start_date=start_date,
        end_date=end_date,
    )


@st.cache_data(ttl=4 * 3600, show_spinner=False)
def load_fred(fred_series: str, start_date: str, end_date: str, invert: bool):
    return fetch_forex(
        fred_series=fred_series,
        start_date=start_date,
        end_date=end_date,
        invert=invert,
    )


# ── Sidebar controls ──────────────────────────────────────────────────────────

with st.sidebar:
    st.header("Settings")

    pair_name = st.selectbox("Currency Pair", list(PAIRS.keys()))
    pair = PAIRS[pair_name]

    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input("Start", value=pd.Timestamp("2022-01-01"))
    with col2:
        end_date = st.date_input("End", value=pd.Timestamp("2024-12-31"))

    smoothing = st.slider("Sentiment smoothing (days)", 1, 30, 5)

    show_events = st.checkbox("Show event annotations", value=True)

    run_button = st.button("Fetch & Analyze", type="primary", use_container_width=True)

    st.divider()
    st.caption("Data: GDELT DOC API (free) · FRED API")
    st.caption("Cache TTL: 4 hours")


# ── Main analysis ─────────────────────────────────────────────────────────────

if run_button:
    start_str = str(start_date)
    end_str = str(end_date)

    with st.spinner("Fetching GDELT sentiment..."):
        try:
            sentiment_df = load_gdelt(
                base_codes=tuple(pair["gdelt_base"]),
                quote_codes=tuple(pair["gdelt_quote"]),
                start_date=start_str,
                end_date=end_str,
            )
        except Exception as e:
            st.error(f"GDELT fetch failed: {e}")
            st.stop()

    with st.spinner("Fetching forex prices from FRED..."):
        try:
            forex_df = load_fred(
                fred_series=pair["fred_series"],
                start_date=start_str,
                end_date=end_str,
                invert=pair["invert"],
            )
        except Exception as e:
            st.error(f"FRED fetch failed: {e}")
            st.stop()

    sentiment_df["sentiment_smooth"] = (
        sentiment_df["sentiment_diff"].rolling(smoothing, min_periods=1).mean()
    )

    merged = align_and_merge(sentiment_df, forex_df)
    st.success(f"Loaded {len(merged)} trading days of aligned data.")

    events = get_events_for_pair(pair_name, start_date, end_date) if show_events else []

    # ── Overview chart ─────────────────────────────────────────────────────────

    st.subheader(f"{pair_name} — Price vs News Sentiment")

    fig = make_subplots(
        rows=2, cols=1,
        shared_xaxes=True,
        subplot_titles=["Exchange Rate", f"Sentiment Differential ({smoothing}d smooth)"],
        vertical_spacing=0.08,
        row_heights=[0.6, 0.4],
    )

    fig.add_trace(
        go.Scatter(
            x=merged.index, y=merged["price"], name=pair_name,
            line=dict(color="#2563eb", width=1.5),
        ),
        row=1, col=1,
    )

    fig.add_trace(
        go.Scatter(
            x=merged.index,
            y=merged.get("sentiment_smooth", merged["sentiment_diff"]),
            name="Sentiment diff",
            line=dict(color="#16a34a", width=1.5),
            fill="tozeroy",
            fillcolor="rgba(22,163,74,0.1)",
        ),
        row=2, col=1,
    )

    if events:
        add_event_annotations(fig, events, row=1)

    fig.update_layout(height=550, showlegend=True, hovermode="x unified")
    st.plotly_chart(fig, use_container_width=True)

    if events:
        with st.expander(f"Event annotations ({len(events)} events)"):
            event_rows = [
                {"Date": str(e["date"]), "Event": e["label"], "Category": e["category"]}
                for e in events
            ]
            st.dataframe(pd.DataFrame(event_rows), use_container_width=True, hide_index=True)

    # ── Lag correlation ────────────────────────────────────────────────────────

    st.subheader("Lag Correlation Sweep")
    st.caption(
        "Negative lag = sentiment leads price (sentiment at t predicts return at t+|lag|). "
        "Positive lag = price leads sentiment."
    )

    lag_df = lag_correlation_sweep(merged, lag_range=LAG_RANGE)

    colors = ["crimson" if p < 0.05 else "steelblue" for p in lag_df["p_value"]]
    fig_lag = go.Figure(go.Bar(
        x=lag_df["lag"],
        y=lag_df["correlation"],
        marker_color=colors,
        hovertemplate="Lag: %{x}d<br>Corr: %{y:.3f}<extra></extra>",
    ))
    fig_lag.add_hline(y=0, line_dash="dash", line_color="black", line_width=0.5)
    fig_lag.update_layout(
        height=350,
        xaxis_title="Lag (trading days)",
        yaxis_title="Pearson r",
        title="Red bars = p < 0.05",
    )
    st.plotly_chart(fig_lag, use_container_width=True)

    # ── Rolling correlation ────────────────────────────────────────────────────

    st.subheader("60-Day Rolling Correlation (sentiment leads by 1 day)")
    rolling_corr = compute_rolling_correlation(merged, lag=1, window=60)

    fig_roll = go.Figure(go.Scatter(
        x=rolling_corr.index,
        y=rolling_corr,
        line=dict(color="#7c3aed", width=1.5),
        fill="tozeroy",
        fillcolor="rgba(124,58,237,0.1)",
    ))
    fig_roll.add_hline(y=0, line_dash="dash", line_color="gray")
    fig_roll.update_layout(height=280, yaxis_title="Pearson r", xaxis_title="")
    st.plotly_chart(fig_roll, use_container_width=True)

    # ── Granger causality ──────────────────────────────────────────────────────

    st.subheader("Granger Causality Test")

    with st.spinner("Running Granger causality tests..."):
        gc = run_granger_tests(merged, max_lag=GRANGER_MAX_LAG)

    st.info(gc["summary"])

    col_a, col_b = st.columns(2)

    with col_a:
        st.markdown("**Sentiment → Price** (F-test p-values per lag)")
        s2r = pd.DataFrame.from_dict(
            gc["sentiment_causes_price"], orient="index", columns=["p_value"]
        )
        s2r.index.name = "lag"
        s2r["significant"] = s2r["p_value"] < 0.05
        st.dataframe(s2r.style.map(
            lambda v: "background-color: #dcfce7" if v else "", subset=["significant"]
        ))

    with col_b:
        st.markdown("**Price → Sentiment** (F-test p-values per lag)")
        r2s = pd.DataFrame.from_dict(
            gc["price_causes_sentiment"], orient="index", columns=["p_value"]
        )
        r2s.index.name = "lag"
        r2s["significant"] = r2s["p_value"] < 0.05
        st.dataframe(r2s.style.map(
            lambda v: "background-color: #dcfce7" if v else "", subset=["significant"]
        ))

    with st.expander("Stationarity checks (ADF test)"):
        st.dataframe(pd.DataFrame(gc["stationarity"]))

else:
    st.info("Configure the settings in the sidebar and click **Fetch & Analyze**.")
    st.markdown("""
    ### What this page does
    1. Pulls daily **GDELT Global Knowledge Graph** tone scores for the countries
       behind each side of a currency pair
    2. Computes a **sentiment differential** (base country tone − quote country tone)
    3. Fetches the **daily exchange rate** from FRED
    4. Annotates the chart with **curated macro events** (central bank decisions,
       crises, elections)
    5. Runs a **lag correlation sweep** to find if/when sentiment leads or follows price
    6. Runs **Granger causality tests** to formally test predictive relationships

    Results are cached for 4 hours so repeat fetches are instant.
    """)
