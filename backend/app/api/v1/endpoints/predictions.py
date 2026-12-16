"""ML prediction endpoints."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, paginate, require_admin
from app.db.session import get_db
from app.models import District, MLModelVersion, Prediction, User
from app.schemas.recommendation import PredictionIn, PredictionOut
from app.services import ml_service

router = APIRouter(prefix="/predictions", tags=["predictions"])


@router.post("", response_model=PredictionOut)
def create_prediction(payload: PredictionIn, user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    if not db.get(District, payload.district_id):
        raise HTTPException(status_code=404, detail="District not found")
    try:
        result = ml_service.runtime.predict(payload.model_dump())
    except ml_service.ModelUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    version_row = db.scalar(select(MLModelVersion).where(MLModelVersion.version == result["model_version"]))
    explanation = (
        f"The {result['model_version']} {ml_service.runtime.metadata().get('algorithm')} model predicts "
        f"'{result['predicted_crop']}' with probability {result['probability']:.2f} from soil, season and "
        "climate features. Model performance metrics and dataset provenance are in ml/artifacts and "
        "docs/ML_METHODOLOGY.md; the model approximates the documented rule engine, it is not "
        "field-trial validated."
    )
    record = Prediction(
        user_id=user.id,
        model_version_id=version_row.id if version_row else None,
        features=payload.model_dump(),
        predicted_crop=result["predicted_crop"],
        probability=result["probability"],
        explanation={"top_classes": result["top_classes"],
                     "feature_importances": result["feature_importances"]},
    )
    db.add(record)
    db.commit()
    return PredictionOut(
        predicted_crop=result["predicted_crop"],
        probability=result["probability"],
        top_classes=result["top_classes"],
        model_version=result["model_version"],
        feature_importances=result["feature_importances"],
        explanation=explanation,
    )


@router.get("")
def list_predictions(page: int = Query(default=1, ge=1), page_size: int = Query(default=20, ge=1, le=100),
                     user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = select(Prediction).order_by(Prediction.created_at.desc())
    if user.role != "admin":
        stmt = stmt.where(Prediction.user_id == user.id)
    total = len(db.scalars(stmt).all())
    rows = db.scalars(stmt.offset((page - 1) * page_size).limit(page_size)).all()
    items = [{
        "id": r.id, "user_id": r.user_id, "predicted_crop": r.predicted_crop,
        "probability": r.probability, "created_at": r.created_at.isoformat() if r.created_at else None,
        "features": r.features, "explanation": r.explanation,
    } for r in rows]
    return paginate(total, items, page, page_size)


@router.get("/models")
def model_versions(user: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.scalars(select(MLModelVersion).order_by(MLModelVersion.trained_at.desc())).all()
    return [{
        "id": r.id, "version": r.version, "algorithm": r.algorithm,
        "metrics": r.metrics, "dataset_rows": r.dataset_rows,
        "trained_at": r.trained_at.isoformat() if r.trained_at else None,
        "is_active": r.is_active, "notes": r.notes,
    } for r in rows]
