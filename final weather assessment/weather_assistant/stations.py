from datetime import datetime, timedelta, timezone
import math
import re
import unicodedata

import httpx

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
METAR_URL = "https://aviationweather.gov/api/site/metar"
MAX_DISTANCE_KM = 50
HEADERS = {"User-Agent": "ADK-Weather-Assessment/1.0"}

PRESENT_WEATHER = {
    "RA": "Rain", "DZ": "Drizzle", "SHRA": "Rain showers",
    "SN": "Snow", "SHSN": "Snow showers",
    "FG": "Fog", "FZFG": "Freezing fog", "BR": "Mist",
    "TS": "Thunderstorm", "TSRA": "Thunderstorm", "TSSN": "Thunderstorm",
    "FZRA": "Freezing rain", "FZDZ": "Freezing drizzle", "HZ": "Haze",
}
SKY_COVER = {
    "VV": "Sky obscured", "OVC": "Overcast", "BKN": "Mostly cloudy",
    "SCT": "Partly cloudy", "FEW": "Few clouds",
    "NSC": "No significant clouds", "NCD": "No clouds detected",
    "CLR": "Clear skies", "SKC": "Clear skies",
    "CAVOK": "Ceiling and visibility OK",
}


def normalized(text: str) -> str:
    """Compare place names without differences in capitalization or accents."""
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return " ".join("".join(c for c in decomposed if not unicodedata.combining(c)).split())


def matching_city(results: list[dict], location: dict) -> tuple[dict | None, bool]:
    """Use the requested region and country to distinguish cities with the same name."""
    city = normalized(location["city"])
    region = normalized(location.get("region") or "")
    country = normalized(location.get("country") or "")
    code = (location.get("country_code") or "").upper()
    matches = [
        place for place in results
        if normalized(place.get("name") or "") == city
        and (not code or place.get("country_code") == code)
        and (code or not country or normalized(place.get("country") or "") == country)
        and (not region or region in {
            normalized(place.get(field) or "") for field in ("admin1", "admin2", "admin3")
        })
    ]
    matches.sort(key=lambda place: place.get("population") or 0, reverse=True)
    if len(matches) < 2:
        return (matches[0] if matches else None), False
    first, second = matches[:2]
    if (first.get("population") or 0) >= max(100000, 10 * (second.get("population") or 0)):
        return first, False
    return None, True


def station_distance(lat: float, lon: float, station_lat: float, station_lon: float) -> float:
    """Measure the distance along the Earth's surface in kilometres."""
    delta_lat = math.radians(station_lat - lat)
    delta_lon = math.radians(station_lon - lon)
    haversine = math.sin(delta_lat / 2) ** 2 + (
        math.cos(math.radians(lat)) * math.cos(math.radians(station_lat)) * math.sin(delta_lon / 2) ** 2
    )
    return 6371 * 2 * math.asin(math.sqrt(min(haversine, 1)))


def nearest_observation(
    rows: list[dict], lat: float, lon: float, now: datetime,
) -> tuple[dict, datetime, float] | None:
    """Find a fresh nearby report, preferring stations with complete readings."""
    candidates = []
    for row in rows:
        try:
            station = row["icaoId"]
            if not re.fullmatch(r"[A-Z0-9]{4}", station):
                continue
            raw_time = row["obsTime"]
            observed = (
                datetime.fromtimestamp(raw_time, timezone.utc)
                if isinstance(raw_time, (int, float))
                else datetime.fromisoformat(raw_time)
            )
            distance = station_distance(lat, lon, float(row["lat"]), float(row["lon"]))
        except (KeyError, TypeError, ValueError, OverflowError, OSError):
            continue
        if (
            observed.tzinfo and now - timedelta(hours=3) <= observed <= now + timedelta(minutes=10)
            and distance <= MAX_DISTANCE_KM
        ):
            candidates.append((row, observed, distance))
    return min(
        candidates,
        key=lambda candidate: (not has_complete_readings(candidate[0]), candidate[2], -candidate[1].timestamp()),
        default=None,
    )


def relative_humidity(temperature: float | None, dew_point: float | None) -> float | None:
    """Estimate humidity from temperature and dew point in the same report."""
    if temperature is None or dew_point is None or dew_point > temperature + 0.5:
        return None
    vapor_exponent = 17.67 * dew_point / (dew_point + 243.5)
    saturation_exponent = 17.67 * temperature / (temperature + 243.5)
    return round(min(100, 100 * math.exp(vapor_exponent - saturation_exponent)), 1)


def weather_conditions(row: dict) -> str | None:
    """Read reported weather first, then fall back to reported cloud cover."""
    weather = (row.get("wxString") or "").split()
    if weather:
        return ", ".join(PRESENT_WEATHER.get(code.lstrip("+-"), f"METAR code {code}") for code in weather)
    covers = {row.get("cover")}
    covers.update(layer.get("cover") for layer in row.get("clouds") or [])
    if "CAVOK" in (row.get("rawOb") or "").split():
        covers.add("CAVOK")
    return next((description for cover, description in SKY_COVER.items() if cover in covers), None)


def station_temperature(value: object) -> float | None:
    """Drop missing values and station readings outside a plausible range."""
    if isinstance(value, (int, float)) and not isinstance(value, bool) and -100 <= value <= 75:
        return float(value)
    return None


def has_complete_readings(record: dict) -> bool:
    """Check whether this one station can supply everything the advisor needs."""
    temperature = station_temperature(record.get("temp"))
    dew_point = station_temperature(record.get("dewp"))
    return relative_humidity(temperature, dew_point) is not None and weather_conditions(record) is not None


async def get_station_observation(location: dict) -> dict:
    """Find a recent NOAA METAR observation near a geocoded city."""
    params = {"name": location["city"], "count": 25}
    if location.get("country_code"):
        params["countryCode"] = location["country_code"]
    try:
        async with httpx.AsyncClient(headers=HEADERS, timeout=10) as client:
            geocoding = await client.get(GEOCODING_URL, params=params)
            geocoding.raise_for_status()
            place, ambiguous = matching_city(geocoding.json().get("results", []), location)
            if ambiguous:
                return {"question": f"Which {location['city']} do you mean? Please specify the region or country."}
            if place is None:
                return {"note": "The city could not be matched to the supplied region or country."}
            lat, lon = float(place["latitude"]), float(place["longitude"])
            lat_delta = MAX_DISTANCE_KM / 111.2
            lon_delta = lat_delta / max(math.cos(math.radians(abs(lat) + lat_delta)), 0.01)
            bbox = (max(-90, lat - lat_delta), max(-180, lon - lon_delta),
                    min(90, lat + lat_delta), min(180, lon + lon_delta))
            response = await client.get(METAR_URL, params={
                "bbox": ",".join(f"{coordinate:.4f}" for coordinate in bbox), "format": "json", "hours": 3,
            })
            response.raise_for_status()
            rows = [] if response.status_code == 204 else response.json()
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        return {"note": "The city geocoder or NOAA did not return usable data."}

    nearest = nearest_observation(rows, lat, lon, datetime.now(timezone.utc))
    if nearest is None:
        return {"note": f"No fresh NOAA station observation was available within {MAX_DISTANCE_KM} km."}
    record, observed, _ = nearest
    station = record["icaoId"]
    temperature = station_temperature(record.get("temp"))
    humidity = relative_humidity(temperature, station_temperature(record.get("dewp")))
    return {
        "celsius": temperature,
        "humidity": humidity,
        "conditions": weather_conditions(record),
        "observed_at": observed.isoformat(),
        "station": station,
        "source": f"{METAR_URL}?ids={station}&format=json",
    }
