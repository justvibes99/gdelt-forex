"""
GDELT sentiment fetcher via the free GDELT DOC API v2.

No GCP project, no API key, no auth required.
Uses HTTP (not HTTPS) — the HTTPS endpoint has SSL handshake issues.

API docs: https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/
Country codes: FIPS 10-4 (e.g. JA=Japan, CH=China, GM=Germany, UK=UK, US=US)
"""

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime

import pandas as pd

GDELT_API = "http://api.gdeltproject.org/api/v2/doc/doc"

_RETRY_DELAYS = [3, 8, 20]  # seconds to wait after 429 on attempts 1, 2, 3


def _fetch_tone(fips_code: str, start_date: str, end_date: str) -> pd.Series:
    """
    Fetch daily average tone for a single country from the GDELT DOC API.
    Retries up to 3 times with backoff on HTTP 429 (rate limit).

    Args:
        fips_code:  FIPS 10-4 country code (e.g. "US", "JA", "GM")
        start_date: "YYYY-MM-DD"
        end_date:   "YYYY-MM-DD"

    Returns:
        pd.Series of avg_tone indexed by date
    """
    start_dt = start_date.replace("-", "") + "000000"
    end_dt   = end_date.replace("-", "")   + "235959"

    params = urllib.parse.urlencode({
        "query": f"sourcecountry:{fips_code}",
        "mode": "timelinetone",
        "format": "json",
        "startdatetime": start_dt,
        "enddatetime": end_dt,
    })
    url = f"{GDELT_API}?{params}"

    last_exc = None
    for attempt, delay in enumerate([0] + _RETRY_DELAYS):
        if delay:
            print(f"  Rate limited — retrying {fips_code} in {delay}s (attempt {attempt + 1}/4)...")
            time.sleep(delay)
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                body = r.read()
            break  # success
        except urllib.error.HTTPError as e:
            if e.code == 429:
                last_exc = e
                continue
            raise
    else:
        raise last_exc

    if not body:
        return pd.Series(dtype=float, name=fips_code)

    data = json.loads(body)
    records = data.get("timeline", [{}])[0].get("data", [])

    if not records:
        return pd.Series(dtype=float, name=fips_code)

    dates  = [datetime.strptime(rec["date"], "%Y%m%dT%H%M%SZ").date() for rec in records]
    values = [rec["value"] for rec in records]

    return pd.Series(values, index=pd.to_datetime(dates), name=fips_code)


def fetch_country_sentiment(
    fips_codes: list[str],
    start_date: str,
    end_date: str,
) -> pd.DataFrame:
    """
    Fetch daily tone for a list of countries and return their average.
    Multiple countries are fetched individually and averaged (e.g. for Eurozone).

    Returns DataFrame with columns: avg_tone, article_count (stub)
    Indexed by date.
    """
    series_list = []

    for code in fips_codes:
        print(f"  Fetching GDELT tone for {code} ({start_date} → {end_date})...")
        s = _fetch_tone(code, start_date, end_date)
        series_list.append(s)
        time.sleep(1.5)  # be polite to the free API

    df = pd.concat(series_list, axis=1)
    result = pd.DataFrame({"avg_tone": df.mean(axis=1)})
    return result


def fetch_pair_sentiment(
    base_codes: list[str],
    quote_codes: list[str],
    start_date: str,
    end_date: str,
) -> pd.DataFrame:
    """
    Fetch sentiment for both sides of a currency pair and return the differential.

    Returns DataFrame with columns:
      base_tone, quote_tone, sentiment_diff, sentiment_diff_5d
    """
    print(f"Fetching base ({base_codes})...")
    base_df  = fetch_country_sentiment(base_codes,  start_date, end_date)

    print(f"Fetching quote ({quote_codes})...")
    quote_df = fetch_country_sentiment(quote_codes, start_date, end_date)

    combined = pd.DataFrame({
        "base_tone":  base_df["avg_tone"],
        "quote_tone": quote_df["avg_tone"],
    })

    combined["sentiment_diff"]    = combined["base_tone"] - combined["quote_tone"]
    combined["sentiment_diff_5d"] = combined["sentiment_diff"].rolling(5).mean()

    return combined.dropna(subset=["base_tone", "quote_tone"])
