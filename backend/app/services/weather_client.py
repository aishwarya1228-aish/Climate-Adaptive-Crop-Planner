"""Open-Meteo weather integration (genuine provider, no fabricated values).

Attribution: weather data by Open-Meteo.com (CC BY 4.0).
APIs used:
  - Forecast API  : current conditions + daily forecast (up to 16 days)
  - Archive API   : ERA5 reanalysis historical daily series
Degrades gracefully (WeatherError) when the network or provider is unavailable.
"""
import logging
from datetime import datetime, timedelta

import httpx

from app.core.config import settings

logger = logging.getLogger("agroclimate.weather")

ATTRIBUTION = "Weather data by Open-Meteo.com (CC BY 4.0)"

WEATHER_CODES = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Depositing rime fog", 51: "Light drizzle", 53: "Moderate drizzle",
    55: "Dense drizzle", 61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
    71: "Slight snow", 73: "Moderate snow", 75: "Heavy snow", 80: "Rain showers",
    81: "Moderate rain showers", 82: "Violent rain showers", 95: "Thunderstorm",
    96: "Thunderstorm with hail", 99: "Severe thunderstorm with hail",
}


class WeatherError(Exception):
    """Raised when the weather provider cannot be reached or returns bad data."""


def _timeout() -> httpx.Timeout:
    return httpx.Timeout(settings.WEATHER_TIMEOUT_SECONDS)


def _get(url: str, params: dict) -> dict:
    try:
        response = httpx.get(url, params=params, timeout=_timeout())
        response.raise_for_status()
        return response.json()
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("Weather provider request failed: %s", exc)
        raise WeatherError(str(exc)) from exc


def code_to_text(code: int | None) -> str:
    if code is None:
        return "Unknown"
    return WEATHER_CODES.get(int(code), f"Code {code}")


def fetch_current(latitude: float, longitude: float) -> dict:
    payload = _get(
        f"{settings.OPEN_METEO_BASE}/forecast",
        {
            "latitude": latitude, "longitude": longitude, "timezone": "auto",
            "current": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,weather_code",
        },
    )
    cur = payload.get("current", {})
    return {
        "latitude": payload.get("latitude", latitude),
        "longitude": payload.get("longitude", longitude),
        "temperature_c": cur.get("temperature_2m"),
        "humidity_pct": cur.get("relative_humidity_2m"),
        "precipitation_mm": cur.get("precipitation"),
        "wind_speed_kmh": cur.get("wind_speed_10m"),
        "weather_code": cur.get("weather_code"),
        "condition": code_to_text(cur.get("weather_code")),
        "observed_at": cur.get("time"),
        "data_type": "observed",
        "source": ATTRIBUTION,
    }


def fetch_forecast(latitude: float, longitude: float, days: int = 14) -> dict:
    payload = _get(
        f"{settings.OPEN_METEO_BASE}/forecast",
        {
            "latitude": latitude, "longitude": longitude, "timezone": "auto",
            "forecast_days": min(max(days, 1), 16),
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
        },
    )
    daily = payload.get("daily", {})
    return {
        "dates": daily.get("time", []),
        "temp_max_c": daily.get("temperature_2m_max", []),
        "temp_min_c": daily.get("temperature_2m_min", []),
        "precip_mm": daily.get("precipitation_sum", []),
        "data_type": "forecast",
        "source": ATTRIBUTION,
    }


def fetch_archive_daily(latitude: float, longitude: float, start_date: str, end_date: str) -> dict:
    payload = _get(
        f"{settings.OPEN_METEO_ARCHIVE_BASE}/archive",
        {
            "latitude": latitude, "longitude": longitude,
            "start_date": start_date, "end_date": end_date, "timezone": "auto",
            "daily": "temperature_2m_mean,precipitation_sum",
        },
    )
    daily = payload.get("daily", {})
    return {
        "dates": daily.get("time", []),
        "temp_mean_c": daily.get("temperature_2m_mean", []),
        "precip_mm": daily.get("precipitation_sum", []),
        "data_type": "historical_reanalysis",
        "source": ATTRIBUTION,
    }


def summarize_forecast(forecast: dict) -> dict:
    """Derived statistics used by advisory and risk services."""
    tmax = [t for t in forecast.get("temp_max_c", []) if t is not None]
    tmin = [t for t in forecast.get("temp_min_c", []) if t is not None]
    precip = [p for p in forecast.get("precip_mm", []) if p is not None]
    out = {
        "forecast_days": len(forecast.get("dates", [])),
        "temp_max": max(tmax) if tmax else None,
        "temp_min": min(tmin) if tmin else None,
        "mean_temp": sum(tmax + tmin) / len(tmax + tmin) if (tmax or tmin) else None,
        "total_precip_mm": sum(precip) if precip else None,
        "max_daily_precip_mm": max(precip) if precip else None,
    }
    return out


def historical_monthly_totals(latitude: float, longitude: float, years: int = 10) -> dict:
    """Aggregate ERA5 reanalysis daily data into monthly and yearly summaries."""
    end = datetime.utcnow().replace(day=1) - timedelta(days=1)
    start = end.replace(year=end.year - years)
    series = fetch_archive_daily(latitude, longitude, start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d"))
    monthly: dict[str, dict] = {}
    yearly: dict[str, dict] = {}
    for date, temp, precip in zip(series["dates"], series["temp_mean_c"], series["precip_mm"]):
        if not date:
            continue
        month_key = date[:7]
        year_key = date[:4]
        m = monthly.setdefault(month_key, {"temp_sum": 0.0, "temp_n": 0, "precip": 0.0, "days": 0})
        m["days"] += 1
        if temp is not None:
            m["temp_sum"] += temp
            m["temp_n"] += 1
        if precip is not None:
            m["precip"] += precip
        y = yearly.setdefault(year_key, {"precip": 0.0, "days": 0})
        y["days"] += 1
        if precip is not None:
            y["precip"] += precip

    months = {}
    for key, agg in monthly.items():
        months[key] = {
            "year": int(key[:4]), "month": int(key[5:7]),
            "avg_temp_c": round(agg["temp_sum"] / agg["temp_n"], 2) if agg["temp_n"] else None,
            "total_precip_mm": round(agg["precip"], 1),
            "sample_days": agg["days"],
        }
    years_out = {}
    for key, agg in yearly.items():
        years_out[key] = {"year": int(key), "total_precip_mm": round(agg["precip"], 1), "sample_days": agg["days"]}
    complete_years = [v["total_precip_mm"] for v in years_out.values() if v["sample_days"] >= 360]
    annual_rainfall = round(sum(complete_years) / len(complete_years), 1) if complete_years else None
    return {
        "months": months,
        "years": years_out,
        "annual_rainfall_mm": annual_rainfall,
        "coverage": {"start": series["dates"][0] if series["dates"] else None,
                     "end": series["dates"][-1] if series["dates"] else None},
        "source": ATTRIBUTION,
        "data_type": "historical_reanalysis",
    }
