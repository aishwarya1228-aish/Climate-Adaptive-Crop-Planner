"""Pydantic schemas: districts and locations."""
from pydantic import BaseModel


class DistrictOut(BaseModel):
    id: int
    name: str
    name_ta: str
    region: str
    latitude: float
    longitude: float

    model_config = {"from_attributes": True}


class LocationValidationOut(BaseModel):
    valid: bool
    inside_tamil_nadu: bool
    nearest_district: str | None
    nearest_distance_km: float | None
    message: str
