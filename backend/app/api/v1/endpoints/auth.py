"""Authentication endpoints: register, login, refresh, logout."""
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.rate_limit import enforce_rate_limit
from app.core.security import (
    create_access_token, create_refresh_token, decode_token, hash_password, verify_password,
)
from app.db.session import get_db
from app.models import User
from app.schemas.auth import LoginIn, RefreshIn, RegisterIn, TokenPair
from app.services.audit import log_action

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/register", response_model=TokenPair, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterIn, request: Request, db: Session = Depends(get_db)):
    await enforce_rate_limit(request, scope="register")
    if db.scalar(select(User).where(User.email == payload.email.lower())):
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    user = User(
        email=payload.email.lower(),
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
        role="farmer",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    log_action(db, user_id=user.id, action="auth.register", resource="user", detail=f"role={user.role}", ip=request.client.host if request.client else None)
    return TokenPair(
        access_token=create_access_token(user.id, user.role),
        refresh_token=create_refresh_token(user.id, user.role),
        role=user.role, full_name=user.full_name,
    )


@router.post("/login", response_model=TokenPair)
async def login(payload: LoginIn, request: Request, db: Session = Depends(get_db)):
    await enforce_rate_limit(request, scope="login", limit=10)
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if not user or not verify_password(payload.password, user.hashed_password):
        log_action(db, user_id=None, action="auth.login_failed", resource="user",
                   detail=payload.email.lower()[:120], ip=request.client.host if request.client else None)
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is deactivated")
    log_action(db, user_id=user.id, action="auth.login", resource="user", ip=request.client.host if request.client else None)
    return TokenPair(
        access_token=create_access_token(user.id, user.role),
        refresh_token=create_refresh_token(user.id, user.role),
        role=user.role, full_name=user.full_name,
    )


@router.post("/refresh", response_model=TokenPair)
async def refresh(payload: RefreshIn, request: Request, db: Session = Depends(get_db)):
    await enforce_rate_limit(request, scope="refresh", limit=30)
    claims = decode_token(payload.refresh_token, "refresh")
    if not claims:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")
    user = db.get(User, int(claims.get("sub", 0)))
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="Account not found or deactivated")
    return TokenPair(
        access_token=create_access_token(user.id, user.role),
        refresh_token=create_refresh_token(user.id, user.role),
        role=user.role, full_name=user.full_name,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    # Stateless JWTs: logout is recorded for audit and the client discards tokens.
    log_action(db, user_id=user.id, action="auth.logout", resource="user")
    return None
