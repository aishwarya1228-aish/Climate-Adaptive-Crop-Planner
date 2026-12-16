"""Pydantic schemas: notifications and admin payloads."""
from datetime import datetime

from pydantic import BaseModel, Field


class NotificationOut(BaseModel):
    id: int
    kind: str
    title: str
    body: str
    is_read: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class BroadcastIn(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    body: str = Field(min_length=2)
    kind: str = Field(default="advisory", pattern="^(climate_alert|weather_alert|advisory|system)$")


class AdminUserUpdate(BaseModel):
    role: str | None = Field(default=None, pattern="^(farmer|admin)$")
    is_active: bool | None = None
