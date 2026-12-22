"""Sowing date advisory endpoints."""
from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import Crop, District, SowingAdvisory, User
from app.schemas.recommendation import SowingAdvisoryOut
from app.services import context as ctx
from app.services.sowing_advisor import build_advisory

router = APIRouter(prefix="/sowing", tags=["sowing"])


@router.get("", response_model=list[SowingAdvisoryOut])
def sowing_advisories(district_id: int | None = None, crop_id: int | None = None,
                      user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    district, lat, lon = ctx.resolve_location(db, user, district_id)
    if district is None:
        raise HTTPException(status_code=400, detail="A district is required for sowing advisories")

    if crop_id:
        crops = [db.get(Crop, crop_id)]
        crops = [c for c in crops if c]
        if not crops:
            raise HTTPException(status_code=404, detail="Crop not found")
    else:
        crops = db.scalars(select(Crop).order_by(Crop.name)).all()

    forecast = None
    try:
        forecast = ctx.forecast_context(db, district, district.latitude, district.longitude)
        forecast = forecast.get("forecast") if forecast else None
    except Exception:
        forecast = None

    today = date.today()
    outputs = []
    for crop in crops:
        req = crop.requirement
        payload = {
            "code": crop.code, "name": crop.name, "name_ta": crop.name_ta,
            "sowing_windows": req.sowing_windows,
            "requirement": {
                "temp_min_c": req.temp_min_c, "temp_max_c": req.temp_max_c,
            },
        }
        advisory = build_advisory(payload, forecast, today)
        if not advisory:
            continue
        db.add(SowingAdvisory(
            user_id=user.id, district_id=district.id, crop_id=crop.id,
            recommended_start=date.fromisoformat(advisory["recommended_start"]),
            recommended_end=date.fromisoformat(advisory["recommended_end"]),
            status=advisory["status"], explanation=advisory["explanation"],
            confidence=advisory["confidence"],
            inputs={"window_label": advisory["window_label"],
                    "forecast_days": len(forecast.get("dates", [])) if forecast else 0},
        ))
        outputs.append(SowingAdvisoryOut(**advisory))
    db.commit()
    return outputs
