"""Crop recommendation endpoints (explainable rule engine)."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import Crop, User
from app.schemas.recommendation import RecommendationResponse
from app.services import context as ctx
from app.services.recommendation_engine import build_recommendations

router = APIRouter(prefix="/recommendations", tags=["recommendations"])


def soil_source_note(soil: dict | None) -> list[str]:
    if not soil:
        return ["No soil record on file: soil pH, fertility and texture factors were excluded from scoring."]
    mapping = {
        "measured_lab": "Soil values were entered from a laboratory soil health report (source: measured_lab).",
        "user_entered": "Soil values were entered manually by the farmer (source: user_entered); accuracy depends on the farmer's input.",
        "external_sourced": "Soil values were imported from an external documented source (source: external_sourced).",
        "estimated": "Soil values are estimates (source: estimated) and carry reduced confidence.",
    }
    return [mapping.get(soil.get("source", "user_entered"),
                        "Soil provenance: " + str(soil.get("source")))]


@router.get("", response_model=RecommendationResponse)
def recommendations(district_id: int | None = None, crop_id: int | None = None,
                     category: str | None = None, limit: int = Query(default=8, ge=1, le=50),
                     user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    district, lat, lon = ctx.resolve_location(db, user, district_id)
    if lat is None or lon is None:
        raise HTTPException(status_code=400, detail="Select a district or set profile coordinates first")

    from app.api.v1.endpoints.crops import load_crops
    crops = load_crops(db, category)
    if crop_id:
        crops = [c for c in crops if c["id"] == crop_id]
        if not crops:
            raise HTTPException(status_code=404, detail="Crop not found")

    soil_record = ctx.latest_soil(db, user, district.id if district else None)
    soil = ctx.soil_evidence(soil_record)
    climate = ctx.climate_context(db, district, lat, lon)

    ranked = build_recommendations(crops, soil, climate, extra_sources=soil_source_note(soil))
    limitations = [
        "Suitability scores are computed only from recorded soil data and provider weather data; missing evidence lowers confidence instead of being assumed.",
        "Crop requirement ranges are compiled agronomic references, not field-trial results for your specific parcel.",
        "Recommendations support planning; validate with local agronomic extension before sowing.",
    ]
    return RecommendationResponse(
        district=district.name if district else None,
        generated_at=datetime.now(timezone.utc),
        soil_available=soil is not None,
        soil_source=soil.get("source") if soil else None,
        weather_available=climate.get("mean_temp_c") is not None,
        rainfall_basis=("ERA5 historical rainfall normal (Open-Meteo archive, CC BY 4.0)"
                        if climate.get("annual_rainfall_mm") is not None
                        else "Historical rainfall normals unavailable for this location"),
        recommendations=ranked[:limit],
        limitations=limitations,
    )
