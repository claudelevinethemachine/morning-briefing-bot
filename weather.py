"""
weather.py — Fetch current conditions and forecast from wttr.in.

wttr.in is a free, no-key-required weather service. We use its JSON API
(format=j1) which returns structured data including hourly forecasts.
"""

import logging
from typing import Optional

import requests

logger = logging.getLogger(__name__)

WTTR_URL = "https://wttr.in/{location}?format=j1"
REQUEST_TIMEOUT = 10  # seconds


def fetch_weather(location: str = "60610") -> Optional[dict]:
    """
    Fetch weather for the given location (ZIP code or city name).

    Returns a flat dict with the fields the email template needs,
    or None if the fetch or parse fails (email will show a placeholder).

    Returned keys:
        temp_f, feels_like_f, condition, humidity, wind_mph, wind_dir,
        high_f, low_f, precip_chance_morning (8 AM), precip_chance_evening (5 PM)
    """
    url = WTTR_URL.format(location=location)
    logger.info(f"Fetching weather for '{location}' from wttr.in…")
    logger.debug(f"URL: {url}")

    try:
        resp = requests.get(url, timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()
    except requests.Timeout:
        logger.error(f"Weather request timed out after {REQUEST_TIMEOUT}s")
        return None
    except requests.HTTPError as e:
        logger.error(f"Weather HTTP error: {e.response.status_code} — {e}")
        return None
    except requests.RequestException as e:
        logger.error(f"Weather network error: {e}")
        return None

    try:
        data = resp.json()
        logger.debug(f"Weather API response: {len(resp.text):,} chars")
    except ValueError as e:
        logger.error(f"Weather response is not valid JSON: {e}")
        logger.debug(f"Raw response: {resp.text[:500]}")
        return None

    return _parse_weather(data)


def _parse_weather(data: dict) -> Optional[dict]:
    """Extract the fields we care about from the wttr.in JSON structure."""
    try:
        current = data["current_condition"][0]
        today   = data["weather"][0]
        hourly  = today.get("hourly", [])

        morning = _find_hourly(hourly, target=800)   # 8:00 AM
        evening = _find_hourly(hourly, target=1700)  # 5:00 PM

        result = {
            "temp_f":               int(current["temp_F"]),
            "feels_like_f":         int(current["FeelsLikeF"]),
            "condition":            current["weatherDesc"][0]["value"],
            "humidity":             int(current["humidity"]),
            "wind_mph":             int(current["windspeedMiles"]),
            "wind_dir":             current.get("winddir16Point", ""),
            "high_f":               int(today["maxtempF"]),
            "low_f":                int(today["mintempF"]),
            "precip_chance_morning": int(morning.get("chanceofrain", 0)) if morning else 0,
            "precip_chance_evening": int(evening.get("chanceofrain", 0)) if evening else 0,
        }

        logger.info(
            f"Weather: {result['temp_f']}°F {result['condition']} | "
            f"H: {result['high_f']}° / L: {result['low_f']}° | "
            f"Wind: {result['wind_mph']} mph {result['wind_dir']} | "
            f"Rain 8AM: {result['precip_chance_morning']}%  5PM: {result['precip_chance_evening']}%"
        )
        return result

    except (KeyError, IndexError, TypeError, ValueError) as e:
        logger.error(f"Failed to parse weather data: {type(e).__name__}: {e}")
        logger.debug(f"Partial data: {str(data)[:500]}")
        return None


def _find_hourly(hourly_list: list, target: int) -> Optional[dict]:
    """
    Return the hourly entry whose 'time' field is closest to `target`
    (e.g. target=800 for 8:00 AM, target=1700 for 5:00 PM).
    """
    if not hourly_list:
        return None
    return min(hourly_list, key=lambda h: abs(int(h.get("time", 0)) - target))
