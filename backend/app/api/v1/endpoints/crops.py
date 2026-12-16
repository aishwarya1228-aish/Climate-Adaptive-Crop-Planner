"""Crop catalogue endpoints."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Crop
from app.schemas.crop import CropDetailOut, CropOut

router = APIRouter(prefix="/crops", tags=["crops"])


def crop_detail(crop: Crop) -> dict:
    req = crop.requirement
    return {
        "id": crop.id, "code": crop.code, "name": crop.name, "name_ta": crop.name_ta,
        "category": crop.category, "seasons": crop.seasons,
        "requirement": {
            "ph_min": req.ph_min, "ph_max": req.ph_max,
            "temp_min_c": req.temp_min_c, "temp_max_c": req.temp_max_c,
            "rainfall_min_mm": req.rainfall_min_mm, "rainfall_max_mm": req.rainfall_max_mm,
            "n_level": req.n_level, "p_level": req.p_level, "k_level": req.k_level,
            "preferred_soils": req.preferred_soils, "sowing_windows": req.sowing_windows,
            "duration_days": req.duration_days, "notes": req.notes,
        },
    }


@router.get("", response_model=list[CropOut])
def list_crops(category: str | None = None, season: str | None = None, db: Session = Depends(get_db)):
    stmt = select(Crop).order_by(Crop.name)
    if category:
        stmt = stmt.where(Crop.category == category)
    if season:
        stmt = stmt.where(Crop.seasons.ilike(f"%{season}%"))
    return db.scalars(stmt).all()


@router.get("/{crop_id}", response_model=CropDetailOut)
def get_crop(crop_id: int, db: Session = Depends(get_db)):
    crop = db.get(Crop, crop_id)
    if not crop:
        raise HTTPException(status_code=404, detail="Crop not found")
    return crop_detail(crop)


def load_crops(db: Session, category: str | None = None) -> list[dict]:
    stmt = select(Crop).order_by(Crop.name)
    if category:
        stmt = stmt.where(Crop.category == category)
    return [crop_detail(c) for c in db.scalars(stmt).all()]
