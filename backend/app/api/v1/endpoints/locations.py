"""Location intelligence endpoints: validation and nearest district."""
import math

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import District
from app.schemas.district import LocationValidationOut

router = APIRouter(prefix="/locations", tags=["locations"])

# Tamil Nadu approximate bounding box (documented in docs/DATA_SOURCES.md)
TN_BOUNDS = {"lat_min": 7.9, "lat_max": 13.6, "lon_min": 76.1, "lon_max": 80.4}


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlmb / 2) ** 2
    return round(2 * radius * math.asin(math.sqrt(a)), 2)


@router.post("/validate", response_model=LocationValidationOut)
def validate_location(latitude: float = Query(ge=-90, le=90), longitude: float = Query(ge=-180, le=180),
                      db: Session = Depends(get_db)):
    inside = (TN_BOUNDS["lat_min"] <= latitude <= TN_BOUNDS["lat_max"]
              and TN_BOUNDS["lon_min"] <= longitude <= TN_BOUNDS["lon_max"])
    districts = db.scalars(select(District)).all()
    nearest, distance = None, None
    if districts:
        nearest = min(districts, key=lambda d: haversine_km(latitude, longitude, d.latitude, d.longitude))
        distance = haversine_km(latitude, longitude, nearest.latitude, nearest.longitude)
    if inside:
        message = "Coordinates lie within the Tamil Nadu bounding box; nearest district headquarters identified."
    else:
        message = "Coordinates lie outside the Tamil Nadu bounding box; nearest district shown for reference only."
    return LocationValidationOut(
        valid=True,
        inside_tamil_nadu=inside,
        nearest_district=nearest.name if nearest else None,
        nearest_distance_km=distance,
        message=message,
    )
