"""Shared request-context helpers: location, soil and climate evidence."""
from __future__ import annotations

import logging
from datetime import datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import District, FarmerProfile, HistoricalWeather, SoilRecord, User, WeatherRecord
from app.services import weather_client
from app.services.weather_client import WeatherError

logger = logging.getLogger("agroclimate.context")


def resolve_location(db: Session, user: User | None, district_id: int | None):
    """Return (district, latitude, longitude) using profile coords or district HQ."""
    district = None
    if district_id:
        district = db.get(District, district_id)
        if not district:
            return None, None, None
    lat = lon = None
    if user:
        profile = db.scalar(select(FarmerProfile).where(FarmerProfile.user_id == user.id))
        if profile:
            if district is None and profile.district_id:
                district = db.get(District, profile.district_id)
            lat, lon = profile.latitude, profile.longitude
    if district is not None and (lat is None or lon is None):
        lat, lon = district.latitude, district.longitude
    return district, lat, lon


def latest_soil(db: Session, user: User | None, district_id: int | None) -> SoilRecord | None:
    """Latest soil record: the user's own first, otherwise the district's latest."""
    stmt = select(SoilRecord).order_by(SoilRecord.recorded_at.desc())
    if user is not None and user.role == "farmer":
        own = db.scalar(stmt.where(SoilRecord.user_id == user.id))
        if own:
            return own
    if district_id:
        return db.scalar(stmt.where(SoilRecord.district_id == district_id))
    if user is not None:
        return db.scalar(stmt.where(SoilRecord.user_id == user.id))
    return None


def soil_evidence(record: SoilRecord | None) -> dict | None:
    if record is None:
        return None
    return {
        "soil_type": record.soil_type,
        "ph": record.ph,
        "nitrogen_kg_ha": record.nitrogen_kg_ha,
        "phosphorus_kg_ha": record.phosphorus_kg_ha,
        "potash_kg_ha": record.potash_kg_ha,
        "organic_carbon_pct": record.organic_carbon_pct,
        "soil_moisture_pct": record.soil_moisture_pct,
        "source": record.source,
        "recorded_at": record.recorded_at.isoformat() if record.recorded_at else None,
        "ownership": "own_record" if record.user_id else "district_record",
    }


def get_cached_weather(db: Session, district: District | None, latitude: float, longitude: float,
                        kind: str, fetch):
    """Cache-aware weather retrieval; returns (payload, fetched_at, cached)."""
    cutoff = datetime.utcnow() - timedelta(minutes=settings.WEATHER_CACHE_MINUTES)
    stmt = select(WeatherRecord).order_by(WeatherRecord.fetched_at.desc())
    row = None
    if district is not None:
        row = db.scalar(stmt.where(WeatherRecord.district_id == district.id, WeatherRecord.kind == kind))
        if row is None or row.fetched_at < cutoff:
            row = None
    if row is not None:
        payload = dict(row.payload)
        payload["cached"] = True
        payload["fetched_at"] = row.fetched_at.isoformat()
        return payload, row.fetched_at, True

    try:
        payload = fetch(latitude, longitude)
    except WeatherError:
        # fall back to the most recent cached row regardless of freshness
        stale = None
        stmt2 = select(WeatherRecord).order_by(WeatherRecord.fetched_at.desc())
        if district is not None:
            stale = db.scalar(stmt2.where(WeatherRecord.district_id == district.id, WeatherRecord.kind == kind))
        if stale is not None:
            payload = dict(stale.payload)
            payload["cached"] = True
            payload["stale"] = True
            payload["fetched_at"] = stale.fetched_at.isoformat()
            return payload, stale.fetched_at, True
        raise
    db.add(WeatherRecord(
        district_id=district.id if district else None,
        latitude=latitude, longitude=longitude, kind=kind, payload=payload,
        observed_at=datetime.fromisoformat(payload["observed_at"]) if payload.get("observed_at") else None,
    ))
    db.commit()
    payload = dict(payload)
    payload["cached"] = False
    return payload, datetime.utcnow(), False


def forecast_context(db: Session, district, latitude: float, longitude: float) -> dict | None:
    try:
        payload, _, _ = get_cached_weather(db, district, latitude, longitude, "forecast",
                                           weather_client.fetch_forecast)
    except WeatherError:
        return None
    summary = weather_client.summarize_forecast(payload)
    if summary.get("mean_temp") is None:
        return None
    return {
        "mean_temp_c": round(summary["mean_temp"], 1),
        "temp_max": summary["temp_max"],
        "temp_min": summary["temp_min"],
        "total_precip_mm": summary["total_precip_mm"],
        "data_type": "forecast",
        "forecast": payload,
    }


def historical_context(db: Session, district: District, years: int = 10) -> dict:
    """Monthly/yearly rainfall and temperature aggregates from stored rows,
    populated from the ERA5 archive when coverage is missing."""
    stored = db.scalars(
        select(HistoricalWeather).where(HistoricalWeather.district_id == district.id)
        .order_by(HistoricalWeather.year, HistoricalWeather.month)
    ).all()
    rows = {(r.year, r.month): r for r in stored}
    this_year = datetime.utcnow().year
    expected = years * 12 - (12 if this_year in range(this_year - years + 1, this_year + 1) else 0)
    if len(rows) < int(expected * 0.8):
        logger.info("Refreshing historical archive for district %s", district.name)
        try:
            agg = weather_client.historical_monthly_totals(district.latitude, district.longitude, years)
            db.execute(delete(HistoricalWeather).where(HistoricalWeather.district_id == district.id))
            db.flush()
            for key, month_row in agg["months"].items():
                db.add(HistoricalWeather(
                    district_id=district.id, year=month_row["year"], month=month_row["month"],
                    avg_temp_c=month_row["avg_temp_c"], total_precip_mm=month_row["total_precip_mm"],
                    sample_days=month_row["sample_days"], source=month_row.get("source", "open-meteo-archive"),
                ))
            db.commit()
            rows = {(r.year, r.month): r for r in db.scalars(
                select(HistoricalWeather).where(HistoricalWeather.district_id == district.id)
            ).all()}
        except WeatherError:
            logger.warning("Historical archive fetch failed for %s", district.name)

    months = [
        {"year": r.year, "month": r.month, "avg_temp_c": r.avg_temp_c,
         "total_precip_mm": r.total_precip_mm, "sample_days": r.sample_days}
        for r in sorted(rows.values(), key=lambda r: (r.year, r.month))
    ]
    years_out: dict[int, dict] = {}
    for r in rows.values():
        bucket = years_out.setdefault(r.year, {"precip": 0.0, "days": 0})
        bucket["precip"] += r.total_precip_mm or 0.0
        bucket["days"] += r.sample_days
    yearly = [{"year": y, "total_precip_mm": round(v["precip"], 1), "sample_days": v["days"]}
              for y, v in sorted(years_out.items())]
    complete = [v["total_precip_mm"] for v in yearly if v["sample_days"] >= 330]
    annual_rainfall = round(sum(complete) / len(complete), 1) if complete else None
    coverage = {
        "start": f"{min(rows)}-01" if rows else None,
        "end": f"{max(rows)}-12" if rows else None,
        "months_stored": len(rows),
    }
    return {
        "months": months, "years": yearly,
        "annual_rainfall_mm": annual_rainfall,
        "coverage": coverage,
        "source": "ERA5 reanalysis via Open-Meteo archive API (CC BY 4.0)",
        "data_type": "historical_reanalysis",
    }


def climate_context(db: Session, district: District | None, latitude: float, longitude: float) -> dict:
    """Combined temperature (forecast) + rainfall (historical normals) context."""
    climate: dict = {}
    forecast = forecast_context(db, district, latitude, longitude)
    if forecast:
        climate.update({k: forecast[k] for k in ("mean_temp_c", "data_type")})
    if district is not None:
        hist = historical_context(db, district)
        if hist.get("annual_rainfall_mm"):
            climate["annual_rainfall_mm"] = hist["annual_rainfall_mm"]
    return climate
