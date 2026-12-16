"""PDF advisory report endpoints."""
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.db.session import get_db
from app.models import AdvisoryReport, Crop, District, FarmerProfile, User
from app.services import context as ctx
from app.services.pdf_report import build_advisory_pdf
from app.services.recommendation_engine import build_recommendations
from app.services.sowing_advisor import build_advisory
from app.services.risk_analyzer import analyze_risks
from app.services.weather_client import ATTRIBUTION

router = APIRouter(prefix="/reports", tags=["reports"])


@router.post("/advisory")
def generate_advisory_report(district_id: int | None = None, crop_id: int | None = None,
                             user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    district, lat, lon = ctx.resolve_location(db, user, district_id)
    if district is None:
        raise HTTPException(status_code=400, detail="A district is required to generate a report")
    profile = db.scalar(select(FarmerProfile).where(FarmerProfile.user_id == user.id))

    from app.api.v1.endpoints.crops import load_crops
    crops = load_crops(db)
    if crop_id:
        crops = [c for c in crops if c["id"] == crop_id]

    soil = ctx.soil_evidence(ctx.latest_soil(db, user, district.id))
    climate = ctx.climate_context(db, district, district.latitude, district.longitude)

    weather = None
    try:
        from app.services import weather_client
        weather, _, _ = ctx.get_cached_weather(
            db, district, district.latitude, district.longitude, "current", weather_client.fetch_current)
    except Exception:
        weather = None

    recs = build_recommendations(crops, soil, climate)[:6]

    forecast = None
    try:
        forecast_ctx = ctx.forecast_context(db, district, district.latitude, district.longitude)
        forecast = forecast_ctx.get("forecast") if forecast_ctx else None
    except Exception:
        forecast = None

    top_crop = crops[0] if crops else None
    if crop_id:
        top_crop = next((c for c in crops if c["id"] == crop_id), top_crop)
    sowing = None
    if top_crop:
        sowing = build_advisory({**top_crop, "requirement": top_crop.get("requirement", {}),
                                  "sowing_windows": top_crop["requirement"]["sowing_windows"]}, forecast)
        sowing["crop_name"] = top_crop["name"]

    historical = None
    try:
        historical = ctx.historical_context(db, district)
    except Exception:
        historical = None

    crop_req = None
    if crop_id:
        crop_row = db.get(Crop, crop_id)
        if crop_row and crop_row.requirement:
            crop_req = {"temp_min_c": crop_row.requirement.temp_min_c,
                        "temp_max_c": crop_row.requirement.temp_max_c}
    risks = analyze_risks(forecast, historical, crop_req)

    report_id = uuid.uuid4().hex[:12]
    report = {
        "report_id": report_id,
        "farmer_name": user.full_name,
        "district_name": district.name, "district_name_ta": district.name_ta,
        "village": profile.village if profile else None,
        "latitude": profile.latitude if profile and profile.latitude else district.latitude,
        "longitude": profile.longitude if profile and profile.longitude else district.longitude,
        "weather": weather, "soil": soil, "recommendations": recs,
        "sowing": sowing, "risks": risks,
        "sources": [ATTRIBUTION, "Crop calendar and requirement ranges: compiled agronomic reference table (docs/DATA_SOURCES.md).",
                    "Soil data provenance is labelled per record (measured/user-entered/external/estimated)."],
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
    pdf_bytes = build_advisory_pdf(report)

    reports_dir = Path(settings.REPORTS_DIR)
    reports_dir.mkdir(parents=True, exist_ok=True)
    file_path = reports_dir / f"advisory_{report_id}.pdf"
    file_path.write_bytes(pdf_bytes)

    top_names = ", ".join(r["crop_name"] for r in recs[:3]) or "no recommendations available"
    db.add(AdvisoryReport(user_id=user.id, file_path=str(file_path),
                          summary=f"Top crops: {top_names}. Risks flagged: {len(risks)}."))
    db.commit()

    return Response(
        content=pdf_bytes, media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="advisory_report_{report_id}.pdf"',
                 "X-Report-Id": report_id},
    )


@router.get("")
def list_reports(page: int = Query(default=1, ge=1), page_size: int = Query(default=20, ge=1, le=100),
                 user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = select(AdvisoryReport).where(AdvisoryReport.user_id == user.id).order_by(AdvisoryReport.generated_at.desc())
    total = len(db.scalars(stmt).all())
    rows = db.scalars(stmt.offset((page - 1) * page_size).limit(page_size)).all()
    return {"total": total, "page": page, "page_size": page_size,
            "items": [{"id": r.id, "summary": r.summary,
                       "generated_at": r.generated_at.isoformat() if r.generated_at else None}
                      for r in rows]}


@router.get("/{report_id}")
def download_report(report_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    record = db.get(AdvisoryReport, report_id)
    if not record or record.user_id != user.id:
        raise HTTPException(status_code=404, detail="Report not found")
    path = Path(record.file_path)
    if not path.exists():
        raise HTTPException(status_code=410, detail="Report file no longer exists on the server")
    return Response(content=path.read_bytes(), media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="advisory_report_{record.id}.pdf"'})
