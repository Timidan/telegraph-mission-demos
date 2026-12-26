"""Current temperature from nearby observations with bounded Open-Meteo fallback."""
import json
import math
import re
from datetime import datetime, timezone

from place_lookup import locate
from public_data import fetch
from CORPORATE_REGISTRY_LOOKUP_GENERAL import US_CODES, US_NAMES

EXAMPLE = {"location": "Lagos, Nigeria"}


def _resolve(location):
    try:
        return locate(location)
    except ValueError:
        # The original search discards a postal abbreviation before geocoding.
        # Keep the qualifier on a second, exact populated-place search.
        match = re.fullmatch(r"([^,\d]{1,80}),\s*([A-Z]{2})", location)
        if not match or match[2] not in US_CODES:
            raise
        rows = json.loads(fetch("geocoding-api.open-meteo.com", "/v1/search",
                                name=location, count=50, language="en")).get("results", [])
        matches = [r for r in rows if r.get("feature_code", "").startswith("PPL")
                   and r["name"].casefold() == match[1].strip().casefold()]
        if (len(matches) != 1 or matches[0].get("country_code") != "US" or
                matches[0].get("admin1", "").upper() != US_NAMES[US_CODES.index(match[2])]):
            raise ValueError("No unique state-qualified city.")
        return matches[0]["latitude"], matches[0]["longitude"]


def _fresh(row, now):
    if not isinstance(row, dict):
        return False
    obs, t = row.get("obsTime"), row.get("temp")
    if (row.get("metarType") not in ("METAR", "SPECI") or type(obs) is not int
            or not 0 <= now - obs < 1800 or type(t) not in (int, float) or not -90 <= t <= 60):
        return False
    # reportTime can be rounded. Compare the actual observation clock and
    # station to the report, including the tenths-of-a-degree group if present.
    raw = row.get("rawOb")
    if not isinstance(raw, str):
        return False
    words = raw.split()
    stamp = datetime.fromtimestamp(obs, timezone.utc).strftime("%d%H%MZ")
    if stamp not in words[:5] or row.get("icaoId") not in words[:4]:
        return False
    precise = re.search(r"\bT([01])(\d{3})(?:[01]\d{3})?\b", raw)
    if precise:
        return (-1 if precise[1] == "1" else 1) * int(precise[2]) / 10 == t
    whole = re.search(r"\s(M?)(\d\d)/(?:M?\d\d|//)?(?=\s|$)", raw)
    return whole is not None and (-1 if whole[1] else 1) * int(whole[2]) == t


def _observation(lat, lon, elevation, radius, now=None):
    width = radius / (110 * max(math.cos(math.radians(lat)), 0.05))
    height = radius / 110
    box = lat-height, lon-width, lat+height, lon+width
    if box[0] < -90 or box[1] < -180 or box[2] > 90 or box[3] > 180:
        return None
    rows = json.loads(fetch("aviationweather.gov", "/api/data/metar",
                            bbox=",".join(f"{x:.5f}" for x in box), format="json"))
    if now is None:
        now = datetime.now(timezone.utc).timestamp()
    candidates = []
    for row in rows:
        if not _fresh(row, now) or not all(type(row.get(k)) in (int, float) for k in ("lat", "lon", "elev")):
            continue
        distance = 111.2 * math.hypot(row["lat"]-lat, (row["lon"]-lon)*math.cos(math.radians(lat)))
        if distance <= radius and abs(row["elev"]-elevation) <= 75:
            candidates.append((distance, -row["obsTime"], row["icaoId"], row["temp"]))
    return min(candidates) if candidates else None


def reading(location):
    location = location.strip()
    # Only explicitly tagged stations bypass city lookup. LIMA is a city name.
    if re.match(r"^(?:ICAO|METAR)\b", location, re.I):
        station = re.fullmatch(r"(?:ICAO|METAR)(?:\s*:\s*|\s+)([A-Z]{4})", location, re.I | re.ASCII)
        if not station:
            raise ValueError("Supply one labelled ICAO identifier.")
        code = station[1].upper()
        rows = json.loads(fetch("aviationweather.gov", "/api/data/metar", ids=code, format="json"))
        if (not isinstance(rows, list) or len(rows) != 1 or not _fresh(rows[0], datetime.now(timezone.utc).timestamp())
                or rows[0]["icaoId"] != code):
            raise ValueError("No unique fresh observation for the requested station.")
        return rows[0]["temp"], code, rows[0]["obsTime"], 0
    lat, lon = _resolve(location)
    key = "temperature_2m"
    doc = json.loads(fetch("api.open-meteo.com", "/v1/forecast", latitude=lat, longitude=lon, current=key))
    point = re.fullmatch(r"[-+.\d]+\s*,\s*[-+.\d]+", location)
    try:
        obs = _observation(lat, lon, doc["elevation"], 1 if point else 10)
    except (OSError, KeyError, TypeError, ValueError, AttributeError):
        obs = None
    if obs:
        distance, negative_time, station, t = obs
        return t, station, -negative_time, round(distance, 2)
    t = doc["current"][key]
    stamp = datetime.fromisoformat(doc["current"]["time"])
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    age = (datetime.now(timezone.utc) - stamp).total_seconds()
    if (doc["utc_offset_seconds"] != 0 or doc["current_units"][key] != "°C" or
            not 0 <= age < 1800 or type(t) not in (int, float) or not -90 <= t <= 60):
        raise OSError("Stale or incomplete current conditions")
    return t, "Open-Meteo", stamp.timestamp(), None


def solve(location):
    return {"temperature_c": reading(location)[0]}
