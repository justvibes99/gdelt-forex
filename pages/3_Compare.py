"""
Multi-Pair Comparison

Compare 2–4 currency pairs with normalized price tracks and optional
sentiment overlays. Global macro events shown as vlines.
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv
from plotly.subplots import make_subplots

load_dotenv()

from config import PAIRS
from data.events import get_events_for_pair
from data.forex import fetch_forex
from data.gdelt import fetch_pair_sentiment
from utils.charts import add_event_annotations

st.set_page_config(
    page_title="Multi-Pair Comparison — GDELT × Forex",
    page_icon="🔀",
    layout="wide",
)

st.title("🔀 Multi-Pair Comparison")
st.caption("Normalized price tracks with optional sentiment overlays")

PAIR_COLORS = {
    "EUR/USD": "#2563eb",
    "GBP/USD": "#16a34a",
    "USD/JPY": "#d97706",
    "USD/CNY": "#dc2626",
    "AUD/USD": "#7c3aed",
}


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

    selected_pairs = st.multiselect(
        "Currency Pairs (2–4)",
        options=list(PAIRS.keys()),
        default=["EUR/USD", "GBP/USD"],
    )

    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input("Start", value=pd.Timestamp("2022-01-01"))
    with col2:
        end_date = st.date_input("End", value=pd.Timestamp("2024-12-31"))

    normalize = st.checkbox("Normalize to 100 at start", value=True)
    show_sentiment = st.checkbox("Show sentiment overlay", value=False)
    show_events = st.checkbox("Show global events", value=True)

    fetch_button = st.button("Fetch & Compare", type="primary", use_container_width=True)

    st.divider()
    st.caption("Cache TTL: 4 hours")


# ── Validation ────────────────────────────────────────────────────────────────

if fetch_button:
    if len(selected_pairs) < 2:
        st.error("Please select at least 2 pairs.")
        st.stop()
    if len(selected_pairs) > 4:
        st.error("Please select at most 4 pairs.")
        st.stop()

    start_str = str(start_date)
    end_str = str(end_date)

    # ── Fetch all pairs ───────────────────────────────────────────────────────

    forex_data: dict[str, pd.DataFrame] = {}
    sentiment_data: dict[str, pd.DataFrame] = {}

    for pair_name in selected_pairs:
        pair = PAIRS[pair_name]

        with st.spinner(f"Fetching {pair_name} price..."):
            try:
                forex_data[pair_name] = load_fred(
                    fred_series=pair["fred_series"],
                    start_date=start_str,
                    end_date=end_str,
                    invert=pair["invert"],
                )
            except Exception as e:
                st.error(f"FRED fetch failed for {pair_name}: {e}")
                st.stop()

        if show_sentiment:
            with st.spinner(f"Fetching {pair_name} sentiment..."):
                try:
                    sentiment_data[pair_name] = load_gdelt(
                        base_codes=tuple(pair["gdelt_base"]),
                        quote_codes=tuple(pair["gdelt_quote"]),
                        start_date=start_str,
                        end_date=end_str,
                    )
                except Exception as e:
                    st.error(f"GDELT fetch failed for {pair_name}: {e}")
                    st.stop()

    st.success(f"Loaded data for {len(selected_pairs)} pairs.")

    # ── Events ────────────────────────────────────────────────────────────────

    # Only use global events for multi-pair view (pair-specific events would clutter)
    global_events = (
        get_events_for_pair("_NONE_", start_date, end_date, include_global=True)
        if show_events else []
    )

    # ── Build main chart ──────────────────────────────────────────────────────

    if show_sentiment:
        fig = make_subplots(
            rows=2, cols=1,
            shared_xaxes=True,
            subplot_titles=["Exchange Rate (normalized)" if normalize else "Exchange Rate", "Sentiment Differential"],
            vertical_spacing=0.08,
            row_heights=[0.6, 0.4],
        )
    else:
        fig = make_subplots(rows=1, cols=1)

    for pair_name in selected_pairs:
        df = forex_data[pair_name]
        color = PAIR_COLORS.get(pair_name, "#6b7280")

        price = df["price"]
        if normalize and len(price) > 0:
            price = (price / price.iloc[0]) * 100

        fig.add_trace(
            go.Scatter(
                x=df.index,
                y=price,
                name=pair_name,
                line=dict(color=color, width=1.5),
                hovertemplate=f"{pair_name}: %{{y:.4f}}<extra></extra>",
            ),
            row=1, col=1,
        )

        if show_sentiment and pair_name in sentiment_data:
            s_df = sentiment_data[pair_name]
            fig.add_trace(
                go.Scatter(
                    x=s_df.index,
                    y=s_df["sentiment_diff"],
                    name=f"{pair_name} sentiment",
                    line=dict(color=color, width=1, dash="dot"),
                    opacity=0.7,
                    showlegend=False,
                    hovertemplate=f"{pair_name} sent: %{{y:.3f}}<extra></extra>",
                ),
                row=2, col=1,
            )

    if show_sentiment:
        fig.add_hline(y=0, line_dash="dash", line_color="gray", row=2, col=1)

    if global_events:
        add_event_annotations(fig, global_events, row=1)

    y_title = "Normalized (base=100)" if normalize else "Exchange Rate"
    fig.update_yaxes(title_text=y_title, row=1, col=1)
    if show_sentiment:
        fig.update_yaxes(title_text="Sentiment diff", row=2, col=1)

    fig.update_layout(
        height=600 if show_sentiment else 450,
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )

    st.plotly_chart(fig, use_container_width=True)

    # ── Global events table ───────────────────────────────────────────────────

    if global_events:
        with st.expander(f"Global event annotations ({len(global_events)} events)"):
            rows = [
                {"Date": str(e["date"]), "Event": e["label"], "Category": e["category"]}
                for e in global_events
            ]
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    # ── Summary stats ─────────────────────────────────────────────────────────

    st.subheader("Summary Statistics")

    stats_rows = []
    for pair_name in selected_pairs:
        df = forex_data[pair_name]
        price = df["price"]
        stats_rows.append({
            "Pair": pair_name,
            "Start Price": f"{price.iloc[0]:.5f}",
            "End Price": f"{price.iloc[-1]:.5f}",
            "Total Return": f"{((price.iloc[-1] / price.iloc[0]) - 1) * 100:+.2f}%",
            "Volatility (ann.)": f"{price.pct_change().std() * (252 ** 0.5) * 100:.1f}%",
            "Trading Days": len(price),
        })

    st.dataframe(pd.DataFrame(stats_rows), use_container_width=True, hide_index=True)

else:
    st.info("Select 2–4 pairs in the sidebar and click **Fetch & Compare**.")
    st.markdown("""
    ### What this page shows
    - **Normalized price tracks**: All pairs rebased to 100 at the start date
      (or raw prices if normalization is off)
    - **Sentiment overlay**: Optional second subplot with daily sentiment differentials
    - **Global macro events**: Ukraine invasion, SVB collapse, US election vlines
    - **Summary stats table**: Total return and annualized volatility per pair

    Note: Pair-specific events (ECB rate decisions, BoJ interventions, etc.) are
    omitted in this view to avoid chart clutter. Use Historical Analysis for those.
    """)
