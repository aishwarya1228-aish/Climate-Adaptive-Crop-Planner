"""District reference endpoints."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import District
from app.schemas.district import DistrictOut

router = APIRouter(prefix="/districts", tags=["districts"])


@router.get("", response_model=list[DistrictOut])
def list_districts(region: str | None = None, q: str | None = None, db: Session = Depends(get_db)):
    stmt = select(District).order_by(District.name)
    if region:
        stmt = stmt.where(District.region == region)
    if q:
        stmt = stmt.where(District.name.ilike(f"%{q}%"))
    return db.scalars(stmt).all()


@router.get("/regions", response_model=list[str])
def list_regions(db: Session = Depends(get_db)):
    return sorted({d.region for d in db.scalars(select(District)).all()})


@router.get("/{district_id}", response_model=DistrictOut)
def get_district(district_id: int, db: Session = Depends(get_db)):
    district = db.get(District, district_id)
    if not district:
        raise HTTPException(status_code=404, detail="District not found")
    return district
