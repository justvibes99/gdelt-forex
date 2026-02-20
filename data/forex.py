"""
Forex price fetcher via FRED API.

FRED is free — get a key at https://fred.stlouisfed.org/docs/api/api_key.html
Set FRED_API_KEY in your .env file.

Key series used:
  DEXUSEU  — USD per 1 EUR  (EUR/USD)
  DEXUSUK  — USD per 1 GBP  (GBP/USD)
  DEXJPUS  — JPY per 1 USD  (invert → USD/JPY)
  DEXCHUS  — CNY per 1 USD  (invert → USD/CNY)
  DEXUSAL  — USD per 1 AUD  (AUD/USD)
"""

import os

import numpy as np
import pandas as pd
import yfinance as yf
from fredapi import Fred


def get_fred_client() -> Fred:
    api_key = os.getenv("FRED_API_KEY")
    if not api_key:
        raise EnvironmentError("FRED_API_KEY not set. Add it to your .env file.")
    return Fred(api_key=api_key)


def fetch_forex(
    fred_series: str,
    start_date: str,
    end_date: str,
    invert: bool = False,
) -> pd.DataFrame:
    """
    Fetch daily forex price from FRED.

    Args:
        fred_series: FRED series ID (e.g. "DEXUSEU")
        start_date:  "YYYY-MM-DD"
        end_date:    "YYYY-MM-DD"
        invert:      If True, return 1/price so the series is expressed as base/quote

    Returns:
        DataFrame with columns: price, log_return
        Indexed by date (business days only — FRED excludes weekends/holidays)
    """
    fred = get_fred_client()
    series = fred.get_series(fred_series, observation_start=start_date, observation_end=end_date)

    df = series.to_frame(name="price").dropna()
    df.index = pd.to_datetime(df.index)
    df.index.name = "date"

    if invert:
        df["price"] = 1.0 / df["price"]

    df["log_return"] = np.log(df["price"]).diff()

    return df.dropna()


def fetch_intraday_yfinance(
    yf_ticker: str,
    lookback_hours: int = 48,
    interval: str = "15m",
) -> pd.DataFrame:
    """
    Fetch intraday OHLCV data from Yahoo Finance.

    Args:
        yf_ticker:      Yahoo Finance ticker (e.g. "EURUSD=X")
        lookback_hours: How many hours of history to fetch (max 60d for 15m interval)
        interval:       Bar interval — "1m", "5m", "15m", "30m", "1h"

    Returns:
        DataFrame with columns: open, high, low, close, volume
        Index: DatetimeIndex in UTC
    """
    period = f"{max(1, round(lookback_hours / 24))}d"
    ticker = yf.Ticker(yf_ticker)
    df = ticker.history(period=period, interval=interval)

    if df.empty:
        return pd.DataFrame(columns=["open", "high", "low", "close", "volume"])

    df.columns = [c.lower() for c in df.columns]
    df = df[["open", "high", "low", "close", "volume"]]
    df.index = df.index.tz_convert("UTC")
    df.index.name = "datetime"

    return df
