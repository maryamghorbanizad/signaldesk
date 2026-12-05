"""SignalDesk Event Popularity Score (pure Python).

Popularity = 0.4*S + 0.3*V + 0.2*R + 0.1*F, every part normalised to 0..100.
S: sales speed (tickets sold in the last 7 days, relative to the best event)
V: views in the last 7 days, relative to the most viewed event
R: share of capacity already registered
F: freshness, falls linearly to zero over 30 days
"""

WEIGHTS = (0.4, 0.3, 0.2, 0.1)
FRESH_DAYS = 30


def ratio(value, maximum):
    if maximum <= 0:
        return 0.0
    return max(0.0, min(100.0, value * 100 / maximum))


def freshness(age_days):
    return ratio(FRESH_DAYS - max(age_days, 0), FRESH_DAYS)


def popularity(sold_7d, max_sold_7d, views_7d, max_views_7d, registered, capacity, age_days):
    parts = (ratio(sold_7d, max_sold_7d), ratio(views_7d, max_views_7d),
             ratio(registered, capacity), freshness(age_days))
    return round(sum(w * p for w, p in zip(WEIGHTS, parts)), 2)


def csv_safe(value):
    """Stop spreadsheet formula injection in exports."""
    text = str(value)
    return "'" + text if text.startswith(("=", "+", "-", "@", "\t", "\r")) else text
