"""Weather intelligence endpoints (current conditions and forecast)."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import User
from app.services import context as ctx
from app.services import weather_client
from app.services.weather_client import WeatherError

router = APIRouter(prefix="/weather", tags=["weather"])


def _resolve(db: Session, user: User, district_id: int | None):
    district, lat, lon = ctx.resolve_location(db, user, district_id)
    if lat is None or lon is None:
        raise HTTPException(status_code=400, detail="Select a district or set profile coordinates first")
    return district, lat, lon


@router.get("/current")
def current_weather(district_id: int | None = None, user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    district, lat, lon = _resolve(db, user, district_id)
    try:
        payload, fetched_at, cached = ctx.get_cached_weather(
            db, district, lat, lon, "current", weather_client.fetch_current)
    except WeatherError:
        raise HTTPException(status_code=503, detail="Weather provider (Open-Meteo) is currently unreachable")
    return payload


@router.get("/forecast")
def forecast(days: int = Query(default=14, ge=1, le=16), district_id: int | None = None,
             user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    district, lat, lon = _resolve(db, user, district_id)
    try:
        payload, fetched_at, cached = ctx.get_cached_weather(
            db, district, lat, lon, "forecast", lambda a, b: weather_client.fetch_forecast(a, b, days))
    except WeatherError:
        raise HTTPException(status_code=503, detail="Weather provider (Open-Meteo) is currently unreachable")
    return payload
