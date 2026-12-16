"""User profile management endpoints."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.security import hash_password, verify_password
from app.db.session import get_db
from app.models import District, FarmerProfile, User
from app.schemas.user import PasswordIn, ProfileIn, ProfileOut, UserOut
from app.services.audit import log_action

router = APIRouter(prefix="/users", tags=["users"])


def _ensure_profile(db: Session, user: User) -> FarmerProfile:
    profile = db.scalar(select(FarmerProfile).where(FarmerProfile.user_id == user.id))
    if profile is None:
        profile = FarmerProfile(user_id=user.id)
        db.add(profile)
        db.flush()
    return profile


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.get("/me/profile", response_model=ProfileOut)
def get_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.scalar(select(FarmerProfile).where(FarmerProfile.user_id == user.id))
    return profile or FarmerProfile(user_id=user.id)


@router.put("/me/profile", response_model=ProfileOut)
def update_profile(payload: ProfileIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if payload.district_id is not None and not db.get(District, payload.district_id):
        raise HTTPException(status_code=404, detail="District not found")
    profile = _ensure_profile(db, user)
    for field, value in payload.model_dump().items():
        setattr(profile, field, value)
    db.commit()
    db.refresh(profile)
    log_action(db, user_id=user.id, action="profile.update", resource="farmer_profile", detail=str(payload.model_dump()))
    return profile


@router.put("/me/password", status_code=204)
def change_password(payload: PasswordIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not verify_password(payload.current_password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    user.hashed_password = hash_password(payload.new_password)
    db.commit()
    log_action(db, user_id=user.id, action="auth.password_change", resource="user")
    return None
