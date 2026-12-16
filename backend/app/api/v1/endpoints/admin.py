"""Administrator endpoints (role protected)."""
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import paginate, require_admin
from app.core.config import settings
from app.db.session import get_db
from app.models import (
    AdvisoryReport, AuditLog, ClimateRiskRecord, Crop, CropRequirement, District,
    FarmerProfile, MLModelVersion, Notification, Prediction, SowingAdvisory, SoilRecord, User,
)
from app.schemas.crop import CropIn
from app.schemas.notification import AdminUserUpdate, BroadcastIn
from app.services import ml_service, weather_client
from app.services.audit import log_action

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])


@router.get("/users")
def list_users(page: int = Query(default=1, ge=1), page_size: int = Query(default=20, ge=1, le=100),
               q: str | None = None, role: str | None = None, db: Session = Depends(get_db)):
    stmt = select(User).order_by(User.created_at.desc())
    if q:
        stmt = stmt.where(User.email.ilike(f"%{q}%") | User.full_name.ilike(f"%{q}%"))
    if role:
        stmt = stmt.where(User.role == role)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.offset((page - 1) * page_size).limit(page_size)).all()
    items = [{"id": u.id, "email": u.email, "full_name": u.full_name, "role": u.role,
              "is_active": u.is_active,
              "created_at": u.created_at.isoformat() if u.created_at else None} for u in rows]
    return paginate(total or 0, items, page, page_size)


@router.patch("/users/{user_id}")
def update_user(user_id: int, payload: AdminUserUpdate, request: Request,
                admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if payload.role is not None:
        user.role = payload.role
    if payload.is_active is not None:
        user.is_active = payload.is_active
    db.commit()
    log_action(db, user_id=admin.id, action="admin.user_update", resource="user",
               detail=f"user={user.id}", ip=request.client.host if request.client else None)
    return {"id": user.id, "role": user.role, "is_active": user.is_active}


@router.get("/audit-logs")
def audit_logs(page: int = Query(default=1, ge=1), page_size: int = Query(default=50, ge=1, le=200),
               db: Session = Depends(get_db)):
    stmt = select(AuditLog).order_by(AuditLog.created_at.desc())
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.offset((page - 1) * page_size).limit(page_size)).all()
    items = [{"id": r.id, "user_id": r.user_id, "action": r.action, "resource": r.resource,
              "detail": r.detail, "ip": r.ip,
              "created_at": r.created_at.isoformat() if r.created_at else None} for r in rows]
    return paginate(total or 0, items, page, page_size)


@router.post("/notifications/broadcast", status_code=201)
def broadcast(payload: BroadcastIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    users = db.scalars(select(User).where(User.is_active.is_(True))).all()
    for user in users:
        db.add(Notification(user_id=user.id, kind=payload.kind, title=payload.title, body=payload.body))
    db.commit()
    log_action(db, user_id=admin.id, action="admin.broadcast", resource="notification",
               detail=f"recipients={len(users)} kind={payload.kind}")
    return {"recipients": len(users)}


@router.get("/analytics")
def analytics(db: Session = Depends(get_db)):
    def count(model):
        return db.scalar(select(func.count()).select_from(model)) or 0
    districts = db.scalars(select(District)).all()
    by_region = {}
    for d in districts:
        by_region[d.region] = by_region.get(d.region, 0) + 1
    return {
        "users": count(User), "districts": count(District), "crops": count(Crop),
        "soil_records": count(SoilRecord), "predictions": count(Prediction),
        "sowing_advisories": count(SowingAdvisory), "risk_records": count(ClimateRiskRecord),
        "reports": count(AdvisoryReport), "districts_by_region": by_region,
    }


@router.get("/advisories")
def advisories(page: int = Query(default=1, ge=1), page_size: int = Query(default=20, ge=1, le=100),
               db: Session = Depends(get_db)):
    stmt = select(SowingAdvisory).order_by(SowingAdvisory.created_at.desc())
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.offset((page - 1) * page_size).limit(page_size)).all()
    items = [{"id": r.id, "user_id": r.user_id, "district_id": r.district_id, "crop_id": r.crop_id,
              "recommended_start": str(r.recommended_start), "recommended_end": str(r.recommended_end),
              "status": r.status, "confidence": r.confidence,
              "created_at": r.created_at.isoformat() if r.created_at else None} for r in rows]
    return paginate(total or 0, items, page, page_size)


@router.get("/models")
def ml_models(db: Session = Depends(get_db)):
    rows = db.scalars(select(MLModelVersion).order_by(MLModelVersion.trained_at.desc())).all()
    return [{"id": r.id, "version": r.version, "algorithm": r.algorithm, "metrics": r.metrics,
             "dataset_rows": r.dataset_rows, "is_active": r.is_active,
             "trained_at": r.trained_at.isoformat() if r.trained_at else None} for r in rows]


@router.get("/weather-status")
def weather_status(db: Session = Depends(get_db)):
    from app.models import WeatherRecord
    latest = db.scalar(select(WeatherRecord).order_by(WeatherRecord.fetched_at.desc()))
    reachable = True
    try:
        weather_client.fetch_current(13.08, 80.27)
    except Exception:
        reachable = False
    return {
        "provider": "Open-Meteo",
        "attribution": weather_client.ATTRIBUTION,
        "provider_reachable": reachable,
        "last_cache_fetch": latest.fetched_at.isoformat() if latest and latest.fetched_at else None,
        "cached_records": db.scalar(select(func.count()).select_from(WeatherRecord)) or 0,
    }


@router.get("/system/health")
def system_health(db: Session = Depends(get_db)):
    from app.db.init_db import check_database
    model_present = False
    model_info = None
    try:
        model_info = ml_service.runtime.metadata()
        model_present = True
    except Exception:
        model_present = False
    return {
        "database_ok": check_database(),
        "ml_model_available": model_present,
        "ml_model_version": model_info.get("version") if model_info else None,
        "ml_metrics": model_info.get("metrics") if model_info else None,
        "reports_dir": settings.REPORTS_DIR,
    }


@router.post("/crops", status_code=201)
def create_crop(payload: CropIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    if db.scalar(select(Crop).where(Crop.code == payload.code)):
        raise HTTPException(status_code=409, detail="Crop code already exists")
    req = payload.requirement.model_dump()
    crop = Crop(code=payload.code, name=payload.name, name_ta=payload.name_ta,
                category=payload.category, seasons=payload.seasons)
    crop.requirement = CropRequirement(**req)
    db.add(crop)
    db.commit()
    db.refresh(crop)
    log_action(db, user_id=admin.id, action="admin.crop_create", resource="crop", detail=f"code={crop.code}")
    return {"id": crop.id, "code": crop.code}


@router.put("/crops/{crop_id}")
def update_crop(crop_id: int, payload: CropIn, admin: User = Depends(require_admin),
                db: Session = Depends(get_db)):
    crop = db.get(Crop, crop_id)
    if not crop:
        raise HTTPException(status_code=404, detail="Crop not found")
    crop.name, crop.name_ta = payload.name, payload.name_ta
    crop.category, crop.seasons = payload.category, payload.seasons
    req = payload.requirement.model_dump()
    for field, value in req.items():
        setattr(crop.requirement, field, value)
    db.commit()
    log_action(db, user_id=admin.id, action="admin.crop_update", resource="crop", detail=f"code={crop.code}")
    return {"id": crop.id, "code": crop.code}


@router.delete("/crops/{crop_id}", status_code=204)
def delete_crop(crop_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    crop = db.get(Crop, crop_id)
    if not crop:
        raise HTTPException(status_code=404, detail="Crop not found")
    db.delete(crop)
    db.commit()
    log_action(db, user_id=admin.id, action="admin.crop_delete", resource="crop", detail=f"id={crop_id}")
    return None


@router.get("/districts")
def admin_districts(db: Session = Depends(get_db)):
    rows = db.scalars(select(District).order_by(District.name)).all()
    return [{"id": d.id, "name": d.name, "region": d.region, "latitude": d.latitude,
             "longitude": d.longitude, "name_ta": d.name_ta} for d in rows]


@router.patch("/districts/{district_id}")
def update_district(district_id: int, region: str, admin: User = Depends(require_admin),
                    db: Session = Depends(get_db)):
    district = db.get(District, district_id)
    if not district:
        raise HTTPException(status_code=404, detail="District not found")
    district.region = region
    db.commit()
    log_action(db, user_id=admin.id, action="admin.district_update", resource="district",
               detail=f"id={district_id} region={region}")
    return {"id": district.id, "region": district.region}
