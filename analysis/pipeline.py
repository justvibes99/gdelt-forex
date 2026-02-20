"""
Merges GDELT sentiment and FRED forex data into a single aligned DataFrame.
Computes lag correlations across a sweep of offsets.
"""

import numpy as np
import pandas as pd
from scipy.stats import pearsonr


def align_and_merge(sentiment_df: pd.DataFrame, forex_df: pd.DataFrame) -> pd.DataFrame:
    """
    Align sentiment (daily, calendar days) with forex prices (business days only).
    Forward-fill sentiment over weekends/holidays so both series share the same index.
    """
    # Reindex sentiment to business days, forward-fill gaps
    bday_index = forex_df.index
    sentiment_aligned = sentiment_df.reindex(bday_index, method="ffill")

    merged = pd.concat([sentiment_aligned, forex_df], axis=1).dropna()
    return merged


def lag_correlation_sweep(
    df: pd.DataFrame,
    sentiment_col: str = "sentiment_diff",
    price_col: str = "log_return",
    lag_range: range = range(-10, 11),
) -> pd.DataFrame:
    """
    Compute Pearson correlation between sentiment at time t and forex return at t+lag
    for each lag in lag_range.

    Negative lag → sentiment leads price (sentiment predicts future returns)
    Positive lag → price leads sentiment (markets move before news)

    Returns DataFrame with columns: lag, correlation, p_value
    """
    results = []
    s = df[sentiment_col].values
    r = df[price_col].values

    for lag in lag_range:
        if lag < 0:
            s_shifted = s[:lag]
            r_shifted = r[-lag:]
        elif lag > 0:
            s_shifted = s[lag:]
            r_shifted = r[:-lag]
        else:
            s_shifted = s
            r_shifted = r

        if len(s_shifted) < 10:
            continue

        corr, pval = pearsonr(s_shifted, r_shifted)
        results.append({"lag": lag, "correlation": corr, "p_value": pval})

    return pd.DataFrame(results)


def compute_rolling_correlation(
    df: pd.DataFrame,
    sentiment_col: str = "sentiment_diff",
    price_col: str = "log_return",
    window: int = 60,
    lag: int = -1,
) -> pd.Series:
    """
    Rolling correlation between sentiment (at given lag) and forex returns.
    Useful for showing that the relationship changes over time.
    """
    s = df[sentiment_col].shift(-lag)  # shift sentiment forward by lag days
    return s.rolling(window).corr(df[price_col])
