# Currency pair definitions
# fred_series: FRED series ID for daily price data
# gdelt_base / gdelt_quote: FIPS country codes for GDELT DOC API (sourcecountry:XX)
#   Note: GDELT uses FIPS codes, NOT ISO — e.g. JA=Japan, CH=China, GM=Germany
# invert: if True, invert the FRED price so it's expressed as base/quote
# yf_ticker: Yahoo Finance ticker for intraday data
#
# Sentiment differential is computed as:
#   tone(gdelt_base countries) - tone(gdelt_quote countries)
# A positive differential means more positive news coverage of the base economy,
# which should theoretically strengthen the base currency (higher price).

PAIRS = {
    "EUR/USD": {
        "fred_series": "DEXUSEU",       # USD per 1 EUR — already base/quote
        "gdelt_base": ["GM", "FR", "IT", "SP", "NL"],  # Eurozone proxies (FIPS)
        "gdelt_quote": ["US"],
        "invert": False,
        "yf_ticker": "EURUSD=X",
    },
    "GBP/USD": {
        "fred_series": "DEXUSUK",       # USD per 1 GBP
        "gdelt_base": ["UK"],
        "gdelt_quote": ["US"],
        "invert": False,
        "yf_ticker": "GBPUSD=X",
    },
    "USD/JPY": {
        "fred_series": "DEXJPUS",       # JPY per 1 USD — need to invert for base/quote
        "gdelt_base": ["US"],
        "gdelt_quote": ["JA"],          # FIPS for Japan
        "invert": True,                 # invert so higher = stronger USD (matches sentiment diff)
        "yf_ticker": "JPY=X",
    },
    "USD/CNY": {
        "fred_series": "DEXCHUS",       # CNY per 1 USD — need to invert
        "gdelt_base": ["US"],
        "gdelt_quote": ["CH"],          # FIPS for China
        "invert": True,
        "yf_ticker": "CNY=X",
    },
    "AUD/USD": {
        "fred_series": "DEXUSAL",       # USD per 1 AUD
        "gdelt_base": ["AS"],           # FIPS for Australia
        "gdelt_quote": ["US"],
        "invert": False,
        "yf_ticker": "AUDUSD=X",
    },
}

# Lag window to sweep when computing cross-correlations (in trading days)
LAG_RANGE = range(-10, 11)

# Granger causality max lag order
GRANGER_MAX_LAG = 5
