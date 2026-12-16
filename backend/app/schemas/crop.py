"""Pydantic schemas: crops and requirements."""
from pydantic import BaseModel, Field


class CropRequirementIn(BaseModel):
    ph_min: float = Field(ge=3, le=10)
    ph_max: float = Field(ge=3, le=10)
    temp_min_c: float = Field(ge=0, le=50)
    temp_max_c: float = Field(ge=0, le=50)
    rainfall_min_mm: int = Field(ge=0, le=5000)
    rainfall_max_mm: int = Field(ge=0, le=8000)
    n_level: str = Field(pattern="^(low|medium|high)$")
    p_level: str = Field(pattern="^(low|medium|high)$")
    k_level: str = Field(pattern="^(low|medium|high)$")
    preferred_soils: str
    sowing_windows: list[dict]
    duration_days: int = Field(ge=20, le=800)
    notes: str | None = None


class CropIn(BaseModel):
    code: str = Field(min_length=2, max_length=50)
    name: str = Field(min_length=2, max_length=100)
    name_ta: str
    category: str
    seasons: str
    requirement: CropRequirementIn


class CropOut(BaseModel):
    id: int
    code: str
    name: str
    name_ta: str
    category: str
    seasons: str

    model_config = {"from_attributes": True}


class CropDetailOut(CropOut):
    requirement: dict | None = None
