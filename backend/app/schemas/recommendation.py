"""Pydantic schemas: crop recommendation, sowing, risk, prediction outputs."""
from datetime import date, datetime

from pydantic import BaseModel, Field


class SuitabilityFactor(BaseModel):
    factor: str
    status: str  # positive | limiting | missing
    detail: str


class CropRecommendationOut(BaseModel):
    crop_id: int
    crop_code: str
    crop_name: str
    crop_name_ta: str
    category: str
    seasons: str
    score: float
    label: str
    factors: list[SuitabilityFactor]
    alternatives: list[str]
    data_sources: list[str]
    confidence: float


class RecommendationResponse(BaseModel):
    district: str | None
    generated_at: datetime
    soil_available: bool
    soil_source: str | None
    weather_available: bool
    rainfall_basis: str
    recommendations: list[CropRecommendationOut]
    limitations: list[str]


class PredictionIn(BaseModel):
    district_id: int
    season: str = Field(pattern="^(Kharif|Rabi|Summer)$")
    soil_ph: float = Field(ge=0, le=14)
    nitrogen_kg_ha: float = Field(ge=0, le=2000)
    phosphorus_kg_ha: float = Field(ge=0, le=2000)
    potash_kg_ha: float = Field(ge=0, le=5000)
    mean_temp_c: float = Field(ge=-10, le=55)
    annual_rainfall_mm: float = Field(ge=0, le=6000)


class PredictionOut(BaseModel):
    predicted_crop: str
    probability: float
    top_classes: list[dict]
    model_version: str | None
    feature_importances: list[dict]
    explanation: str


class SowingAdvisoryOut(BaseModel):
    crop_code: str
    crop_name: str
    crop_name_ta: str
    window_label: str
    recommended_start: date
    recommended_end: date
    status: str
    explanation: str
    confidence: float
    limitations: list[str]


class RiskOut(BaseModel):
    risk_type: str
    severity: str
    detail: str
    data_basis: str
    precautions: list[str]
