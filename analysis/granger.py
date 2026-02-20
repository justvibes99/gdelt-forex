"""
Granger causality tests: does sentiment Granger-cause forex returns?

We test two directions:
  1. sentiment_diff → log_return  (news predicts price)
  2. log_return → sentiment_diff  (price moves affect news tone)

Requirements for valid Granger test:
  - Both series must be stationary (use log returns for price, first-diff for sentiment)
  - No cointegration issues (handled by using returns, not levels)
"""

import pandas as pd
from statsmodels.tsa.stattools import grangercausalitytests, adfuller


def check_stationarity(series: pd.Series, name: str) -> dict:
    """
    Augmented Dickey-Fuller test for stationarity.
    Returns dict with test stat, p-value, and is_stationary flag.
    """
    result = adfuller(series.dropna(), autolag="AIC")
    return {
        "series": name,
        "adf_stat": result[0],
        "p_value": result[1],
        "is_stationary": result[1] < 0.05,
        "critical_1pct": result[4]["1%"],
        "critical_5pct": result[4]["5%"],
    }


def run_granger_tests(
    df: pd.DataFrame,
    max_lag: int = 5,
    sentiment_col: str = "sentiment_diff",
    price_col: str = "log_return",
) -> dict:
    """
    Run Granger causality in both directions.

    Returns a dict with:
      - stationarity: ADF results for both series
      - sentiment_causes_price: p-values per lag order
      - price_causes_sentiment: p-values per lag order
      - summary: plain-language interpretation
    """
    s = df[sentiment_col].diff().dropna()  # first-diff sentiment for stationarity
    r = df[price_col].dropna()

    # Align
    combined = pd.concat([s, r], axis=1).dropna()
    combined.columns = ["sentiment", "returns"]

    # Stationarity checks
    stat_s = check_stationarity(combined["sentiment"], "sentiment_diff (first-diff)")
    stat_r = check_stationarity(combined["returns"], "log_return")

    # Granger tests (statsmodels expects [dependent, cause] column order)
    print("Testing: sentiment → returns...")
    gc_s2r = grangercausalitytests(
        combined[["returns", "sentiment"]], maxlag=max_lag, verbose=False
    )

    print("Testing: returns → sentiment...")
    gc_r2s = grangercausalitytests(
        combined[["sentiment", "returns"]], maxlag=max_lag, verbose=False
    )

    def extract_pvalues(gc_result: dict) -> dict[int, float]:
        return {
            lag: round(tests[0]["ssr_ftest"][1], 4)
            for lag, tests in gc_result.items()
        }

    s2r_pvals = extract_pvalues(gc_s2r)
    r2s_pvals = extract_pvalues(gc_r2s)

    # Interpretation
    s2r_sig = any(p < 0.05 for p in s2r_pvals.values())
    r2s_sig = any(p < 0.05 for p in r2s_pvals.values())

    if s2r_sig and not r2s_sig:
        summary = "Sentiment Granger-causes price returns. News leads markets."
    elif r2s_sig and not s2r_sig:
        summary = "Price returns Granger-cause sentiment. Markets lead news tone."
    elif s2r_sig and r2s_sig:
        summary = "Bidirectional causality. Feedback loop between news and markets."
    else:
        summary = "No significant Granger causality in either direction."

    return {
        "stationarity": [stat_s, stat_r],
        "sentiment_causes_price": s2r_pvals,
        "price_causes_sentiment": r2s_pvals,
        "summary": summary,
    }
