"""
Curated macro events for annotation on charts.
Each event has: date, label, category, pair (or "ALL")
"""

from datetime import date

CATEGORY_COLORS = {
    "central_bank": "#2563eb",   # blue
    "election": "#d97706",        # amber
    "crisis": "#dc2626",          # red
    "geopolitical": "#7c3aed",    # purple
}

# Each event: {date, label, category}
EVENTS: dict[str, list[dict]] = {
    "ALL": [
        {"date": date(2022, 2, 24), "label": "Russia invades Ukraine", "category": "geopolitical"},
        {"date": date(2023, 3, 10), "label": "SVB collapse", "category": "crisis"},
        {"date": date(2024, 11, 5), "label": "US 2024 election", "category": "election"},
    ],
    "EUR/USD": [
        {"date": date(2022, 7, 21), "label": "ECB first rate hike (50bp)", "category": "central_bank"},
        {"date": date(2022, 9, 8), "label": "ECB +75bp", "category": "central_bank"},
        {"date": date(2023, 6, 15), "label": "ECB +25bp (cycle peak signal)", "category": "central_bank"},
        {"date": date(2024, 6, 6), "label": "ECB first cut (25bp)", "category": "central_bank"},
        {"date": date(2024, 9, 12), "label": "ECB second cut", "category": "central_bank"},
        {"date": date(2024, 10, 17), "label": "ECB third cut", "category": "central_bank"},
    ],
    "GBP/USD": [
        {"date": date(2022, 9, 23), "label": "Truss mini-budget crisis", "category": "crisis"},
        {"date": date(2022, 10, 20), "label": "Truss resignation", "category": "crisis"},
        {"date": date(2023, 8, 3), "label": "BoE +25bp (peak)", "category": "central_bank"},
        {"date": date(2024, 8, 1), "label": "BoE first cut (25bp)", "category": "central_bank"},
        {"date": date(2024, 11, 7), "label": "BoE second cut", "category": "central_bank"},
    ],
    "USD/JPY": [
        {"date": date(2022, 9, 22), "label": "BoJ FX intervention (¥2.8T)", "category": "central_bank"},
        {"date": date(2022, 10, 21), "label": "BoJ FX intervention", "category": "central_bank"},
        {"date": date(2024, 3, 19), "label": "BoJ ends NIRP, raises to 0.1%", "category": "central_bank"},
        {"date": date(2024, 7, 31), "label": "BoJ raises to 0.25%", "category": "central_bank"},
        {"date": date(2024, 7, 11), "label": "BoJ suspected FX intervention", "category": "central_bank"},
    ],
    "USD/CNY": [
        {"date": date(2022, 11, 25), "label": "PBoC RRR cut (-25bp)", "category": "central_bank"},
        {"date": date(2023, 3, 17), "label": "PBoC RRR cut (-25bp)", "category": "central_bank"},
        {"date": date(2023, 8, 15), "label": "PBoC LPR cut, FX fixing tightened", "category": "central_bank"},
        {"date": date(2024, 2, 5), "label": "PBoC RRR cut (-50bp)", "category": "central_bank"},
        {"date": date(2024, 9, 24), "label": "PBoC major easing package", "category": "central_bank"},
    ],
    "AUD/USD": [
        {"date": date(2022, 5, 3), "label": "RBA hike cycle starts (+25bp)", "category": "central_bank"},
        {"date": date(2022, 6, 7), "label": "RBA +50bp (accelerates)", "category": "central_bank"},
        {"date": date(2023, 5, 2), "label": "RBA +25bp (cycle peak)", "category": "central_bank"},
        {"date": date(2024, 2, 6), "label": "RBA holds, signals pivot", "category": "central_bank"},
        {"date": date(2025, 2, 18), "label": "RBA first cut (25bp)", "category": "central_bank"},
    ],
}


def get_events_for_pair(
    pair_name: str,
    start_date,
    end_date,
    include_global: bool = True,
) -> list[dict]:
    """
    Return curated events for a pair filtered to [start_date, end_date].

    Args:
        pair_name:      e.g. "EUR/USD"
        start_date:     datetime.date or pd.Timestamp
        end_date:       datetime.date or pd.Timestamp
        include_global: Whether to include ALL-category global shocks

    Returns:
        List of event dicts sorted by date, each with keys:
        date, label, category, color
    """
    events = []

    if include_global:
        events.extend(EVENTS.get("ALL", []))

    events.extend(EVENTS.get(pair_name, []))

    # Normalize date boundaries
    if hasattr(start_date, "date"):
        start_date = start_date.date()
    if hasattr(end_date, "date"):
        end_date = end_date.date()

    filtered = [
        {**e, "color": CATEGORY_COLORS.get(e["category"], "#6b7280")}
        for e in events
        if start_date <= e["date"] <= end_date
    ]

    return sorted(filtered, key=lambda e: e["date"])
