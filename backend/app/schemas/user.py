"""Pydantic schemas: users and farmer profiles."""
from datetime import datetime

from pydantic import BaseModel, Field


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class ProfileIn(BaseModel):
    district_id: int | None = None
    village: str | None = Field(default=None, max_length=255)
    farm_size_acres: float | None = Field(default=None, ge=0, le=100000)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)


class ProfileOut(BaseModel):
    district_id: int | None
    village: str | None
    farm_size_acres: float | None
    latitude: float | None
    longitude: float | None

    model_config = {"from_attributes": True}


class PasswordIn(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)
