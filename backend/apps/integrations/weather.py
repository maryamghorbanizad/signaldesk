"""Open-Meteo forecast API (no key needed)."""
import json
import urllib.parse
import urllib.request

from django.core.cache import cache


def forecast_for(latitude, longitude, day):
    key = f"weather:{latitude}:{longitude}:{day}"
    hit = cache.get(key)
    if hit:
        return hit
    query = urllib.parse.urlencode({
        "latitude": latitude, "longitude": longitude, "timezone": "auto",
        "start_date": day.isoformat(), "end_date": day.isoformat(),
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max",
    })
    try:
        with urllib.request.urlopen(f"https://api.open-meteo.com/v1/forecast?{query}", timeout=6) as response:
            daily = json.load(response)["daily"]
        result = {"available": True, "max": daily["temperature_2m_max"][0],
                  "min": daily["temperature_2m_min"][0], "rain": daily["precipitation_probability_max"][0]}
    except (OSError, ValueError, KeyError, IndexError):
        return {"available": False}
    cache.set(key, result, 3600)
    return result
