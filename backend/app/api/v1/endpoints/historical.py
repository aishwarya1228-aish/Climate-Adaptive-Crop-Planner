"""Historical climate analysis endpoints."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import District, User
from app.services import context as ctx

router = APIRouter(prefix="/historical", tags=["historical"])


@router.get("")
def historical_climate(district_id: int | None = None, years: int = Query(default=10, ge=1, le=30),
                       from_year: int | None = None, to_year: int | None = None,
                       user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    district, _, _ = ctx.resolve_location(db, user, district_id)
    if district is None:
        raise HTTPException(status_code=400, detail="A district is required for historical analysis")
    result = ctx.historical_context(db, district, years)

    months = result["months"]
    yearly = result["years"]
    if from_year:
        months = [m for m in months if m["year"] >= from_year]
        yearly = [y for y in yearly if y["year"] >= from_year]
    if to_year:
        months = [m for m in months if m["year"] <= to_year]
        yearly = [y for y in yearly if y["year"] <= to_year]

    # Seasonal aggregation (classic Indian seasons)
    seasons = {"winter_jan_feb": (1, 2), "summer_mar_may": (3, 5),
               "southwest_monsoon_jun_sep": (6, 9), "northeast_monsoon_oct_dec": (10, 12)}
    seasonal = {}
    for label, (start_m, end_m) in seasons.items():
        rows = [m for m in months if start_m <= m["month"] <= end_m]
        if rows:
            precip = sum(m["total_precip_mm"] or 0 for m in rows) / len(rows)
            temps = [m["avg_temp_c"] for m in rows if m["avg_temp_c"] is not None]
            seasonal[label] = {
                "mean_monthly_precip_mm": round(precip, 1),
                "mean_temp_c": round(sum(temps) / len(temps), 1) if temps else None,
                "months_of_data": len(rows),
            }
    return {
        "district": district.name,
        "months": months,
        "years": yearly,
        "seasonal": seasonal,
        "annual_rainfall_mm": result["annual_rainfall_mm"],
        "coverage": result["coverage"],
        "source": result["source"],
        "data_type": result["data_type"],
        "limitations": [
            "Historical series are ERA5 reanalysis grid values, not station measurements at your farm.",
            "Monthly aggregates only include days present in the provider archive response.",
        ],
    }
