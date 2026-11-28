#!/usr/bin/env python3
"""weather tool: current weather and daily forecast from Open-Meteo as JSON.

Arguments arrive as JSON in TOOL_ARGS, stdout is the tool result. Stdlib
only, no API key (https://open-meteo.com). The place is given either as
`city` (resolved via the Open-Meteo geocoding API) or as `latitude` +
`longitude`. Invalid arguments print {"error": "invalid arguments: ..."}
and exit 1; network/API failures print {"error": ...} and exit 2.
"""

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
USER_AGENT = "weather-tool/1.0"
HTTP_TIMEOUT = 15
DEFAULT_DAYS = 3
MAX_DAYS = 16
MODES = ("current", "forecast", "both")

CURRENT_VARS = (
    "temperature_2m,apparent_temperature,relative_humidity_2m,"
    "precipitation,weather_code,cloud_cover,wind_speed_10m,wind_direction_10m"
)
DAILY_VARS = (
    "weather_code,temperature_2m_max,temperature_2m_min,"
    "precipitation_sum,precipitation_probability_max,wind_speed_10m_max"
)

# WMO weather interpretation codes, as documented by Open-Meteo.
WMO_CODES = {
    0: "clear sky",
    1: "mainly clear", 2: "partly cloudy", 3: "overcast",
    45: "fog", 48: "depositing rime fog",
    51: "light drizzle", 53: "moderate drizzle", 55: "dense drizzle",
    56: "light freezing drizzle", 57: "dense freezing drizzle",
    61: "slight rain", 63: "moderate rain", 65: "heavy rain",
    66: "light freezing rain", 67: "heavy freezing rain",
    71: "slight snow fall", 73: "moderate snow fall", 75: "heavy snow fall",
    77: "snow grains",
    80: "slight rain showers", 81: "moderate rain showers", 82: "violent rain showers",
    85: "slight snow showers", 86: "heavy snow showers",
    95: "thunderstorm",
    96: "thunderstorm with slight hail", 99: "thunderstorm with heavy hail",
}


class ApiError(Exception):
    pass


def _get_json(url, params):
    full = f"{url}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(full, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT) as resp:
            data = json.load(resp)
    except urllib.error.HTTPError as e:
        try:
            reason = json.load(e).get("reason", e.reason)
        except Exception:
            reason = e.reason
        raise ApiError(f"HTTP {e.code} from {url}: {reason}") from None
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise ApiError(f"request to {url} failed: {e}") from None
    if isinstance(data, dict) and data.get("error"):
        raise ApiError(f"API error from {url}: {data.get('reason')}")
    return data


def geocode(city, language):
    data = _get_json(
        GEOCODING_URL,
        {"name": city, "count": 1, "language": language, "format": "json"},
    )
    results = data.get("results") or []
    if not results:
        raise ApiError(f"place not found: {city!r}")
    r = results[0]
    return {
        "name": r.get("name"),
        "admin1": r.get("admin1"),
        "country": r.get("country"),
        "latitude": r["latitude"],
        "longitude": r["longitude"],
    }


def _describe(code):
    return WMO_CODES.get(code, f"unknown code {code}")


def fetch_weather(lat, lon, mode, days):
    params = {
        "latitude": lat,
        "longitude": lon,
        "timezone": "auto",
        "wind_speed_unit": "ms",
    }
    if mode in ("current", "both"):
        params["current"] = CURRENT_VARS
    if mode in ("forecast", "both"):
        params["daily"] = DAILY_VARS
        params["forecast_days"] = days
    data = _get_json(FORECAST_URL, params)

    out = {"timezone": data.get("timezone")}
    if "current" in data:
        cur = data["current"]
        units = data.get("current_units", {})
        out["current"] = {
            "time": cur.get("time"),
            "weather": _describe(cur.get("weather_code")),
            **{k: cur.get(k) for k in CURRENT_VARS.split(",")},
        }
        out["current_units"] = {
            k: units.get(k) for k in CURRENT_VARS.split(",") if k in units
        }
    if "daily" in data:
        d = data["daily"]
        keys = DAILY_VARS.split(",")
        out["daily"] = [
            {
                "date": date,
                "weather": _describe(d["weather_code"][i]),
                **{k: d[k][i] for k in keys},
            }
            for i, date in enumerate(d.get("time", []))
        ]
        units = data.get("daily_units", {})
        out["daily_units"] = {k: units.get(k) for k in keys if k in units}
    return out


def _parse_args(args):
    if not isinstance(args, dict):
        raise ValueError("TOOL_ARGS must be a JSON object")

    city = args.get("city")
    lat, lon = args.get("latitude"), args.get("longitude")
    has_coords = lat is not None or lon is not None
    if city is not None and has_coords:
        raise ValueError("give either city or latitude+longitude, not both")
    if city is None and not has_coords:
        raise ValueError("city or latitude+longitude is required")
    if city is not None:
        if not isinstance(city, str) or not city.strip():
            raise ValueError("city must be a non-empty string")
        city = city.strip()
    else:
        for name, v, lim in (("latitude", lat, 90), ("longitude", lon, 180)):
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                raise ValueError(f"{name} must be a number, got {v!r}")
            if not -lim <= v <= lim:
                raise ValueError(f"{name} must be -{lim}..{lim}, got {v}")

    mode = args.get("mode", "both")
    if mode not in MODES:
        raise ValueError(f"mode must be one of {', '.join(MODES)}, got {mode!r}")

    days = args.get("days", DEFAULT_DAYS)
    if isinstance(days, bool) or not isinstance(days, int):
        raise ValueError(f"days must be an integer, got {days!r}")
    if not 1 <= days <= MAX_DAYS:
        raise ValueError(f"days must be 1..{MAX_DAYS}, got {days}")

    language = args.get("language", "ru")
    if not isinstance(language, str) or not language.isalpha() or len(language) != 2:
        raise ValueError(f"language must be a 2-letter code, got {language!r}")

    return city, lat, lon, mode, days, language.lower()


def main() -> int:
    try:
        args = json.loads(os.environ.get("TOOL_ARGS", "{}"))
        city, lat, lon, mode, days, language = _parse_args(args)
    except (ValueError, TypeError) as e:
        print(json.dumps({"error": f"invalid arguments: {e}"}))
        return 1

    try:
        if city is not None:
            place = geocode(city, language)
        else:
            place = {"latitude": lat, "longitude": lon}
        report = {"place": place}
        report.update(fetch_weather(place["latitude"], place["longitude"], mode, days))
    except (ApiError, KeyError, IndexError, ValueError) as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False))
        return 2

    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
