"""Soil intelligence endpoints."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import District, SoilRecord, User
from app.schemas.soil import SoilRecordIn, SoilRecordOut
from app.services.audit import log_action

router = APIRouter(prefix="/soil", tags=["soil"])


@router.post("/records", response_model=SoilRecordOut, status_code=201)
def create_soil_record(payload: SoilRecordIn, user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    if payload.district_id and not db.get(District, payload.district_id):
        raise HTTPException(status_code=404, detail="District not found")
    record = SoilRecord(user_id=user.id, **payload.model_dump())
    db.add(record)
    db.commit()
    db.refresh(record)
    log_action(db, user_id=user.id, action="soil.create", resource="soil_record",
               detail=f"source={record.source}", meta={"soil_record_id": record.id})
    return record


@router.get("/records", response_model=list[SoilRecordOut])
def list_soil_records(district_id: int | None = None, user_id: int | None = None,
                      limit: int = Query(default=20, ge=1, le=100),
                      user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = select(SoilRecord).order_by(SoilRecord.recorded_at.desc())
    if user.role != "admin":
        stmt = stmt.where(SoilRecord.user_id == user.id)
    elif user_id:
        stmt = stmt.where(SoilRecord.user_id == user_id)
    if district_id:
        stmt = stmt.where(SoilRecord.district_id == district_id)
    return db.scalars(stmt.limit(limit)).all()


@router.get("/records/latest", response_model=SoilRecordOut | None)
def latest_soil_record(district_id: int | None = None,
                       user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = select(SoilRecord).order_by(SoilRecord.recorded_at.desc())
    own = db.scalar(stmt.where(SoilRecord.user_id == user.id))
    if own:
        return own
    if district_id:
        return db.scalar(stmt.where(SoilRecord.district_id == district_id))
    if user.role == "admin":
        return db.scalar(stmt)
    return None


@router.delete("/records/{record_id}", status_code=204)
def delete_soil_record(record_id: int, user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    record = db.get(SoilRecord, record_id)
    if not record or (user.role != "admin" and record.user_id != user.id):
        raise HTTPException(status_code=404, detail="Soil record not found")
    db.delete(record)
    db.commit()
    log_action(db, user_id=user.id, action="soil.delete", resource="soil_record",
               detail=f"id={record_id}")
    return None
