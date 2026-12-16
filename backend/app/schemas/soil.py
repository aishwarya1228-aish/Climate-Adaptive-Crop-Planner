"""Pydantic schemas: soil records."""
from datetime import datetime

from pydantic import BaseModel, Field


class SoilRecordIn(BaseModel):
    district_id: int | None = None
    source: str = Field(pattern="^(measured_lab|user_entered|external_sourced|estimated)$")
    soil_type: str = Field(min_length=2, max_length=100)
    ph: float | None = Field(default=None, ge=0, le=14)
    nitrogen_kg_ha: float | None = Field(default=None, ge=0, le=2000)
    phosphorus_kg_ha: float | None = Field(default=None, ge=0, le=2000)
    potash_kg_ha: float | None = Field(default=None, ge=0, le=5000)
    organic_carbon_pct: float | None = Field(default=None, ge=0, le=20)
    soil_moisture_pct: float | None = Field(default=None, ge=0, le=100)
    notes: str | None = None


class SoilRecordOut(SoilRecordIn):
    id: int
    user_id: int | None
    recorded_at: datetime

    model_config = {"from_attributes": True}
