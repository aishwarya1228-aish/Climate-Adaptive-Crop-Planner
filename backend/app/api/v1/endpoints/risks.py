"""Climate risk analysis endpoints."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import ClimateRiskRecord, Crop, District, Notification, User
from app.schemas.recommendation import RiskOut
from app.services import context as ctx
from app.services.risk_analyzer import analyze_risks

router = APIRouter(prefix="/risks", tags=["risks"])


@router.get("", response_model=list[RiskOut])
def climate_risks(district_id: int | None = None, crop_id: int | None = None,
                  user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    district, lat, lon = ctx.resolve_location(db, user, district_id)
    if district is None:
        raise HTTPException(status_code=400, detail="A district is required for risk analysis")

    requirement = None
    crop = db.get(Crop, crop_id) if crop_id else None
    if crop and crop.requirement:
        requirement = {
            "temp_min_c": crop.requirement.temp_min_c,
            "temp_max_c": crop.requirement.temp_max_c,
        }

    forecast = None
    try:
        context_forecast = ctx.forecast_context(db, district, district.latitude, district.longitude)
        forecast = context_forecast.get("forecast") if context_forecast else None
    except Exception:
        forecast = None

    historical = None
    try:
        historical = ctx.historical_context(db, district)
    except Exception:
        historical = None

    risks = analyze_risks(forecast, historical, requirement)

    high_risks = []
    for risk in risks:
        db.add(ClimateRiskRecord(
            user_id=user.id, district_id=district.id, crop_id=crop.id if crop else None,
            risk_type=risk["risk_type"], severity=risk["severity"], detail=risk["detail"],
            data_basis=risk["data_basis"], precautions=risk["precautions"],
        ))
        if risk["severity"] == "high":
            high_risks.append(risk)
    db.commit()

    if high_risks:
        summary = "; ".join(f"{r['risk_type'].replace('_', ' ')} ({r['severity']})" for r in high_risks)
        db.add(Notification(
            user_id=user.id, kind="climate_alert",
            title="High-severity climate risk detected",
            body=f"Risk analysis for {district.name} flagged: {summary}. Review the Climate Risk page for details and precautions.",
        ))
        db.commit()
    return [RiskOut(**r) for r in risks]
