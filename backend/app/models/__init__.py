"""All ORM models imported for Alembic autogenerate metadata."""
from app.models.users import User, FarmerProfile
from app.models.geography import District
from app.models.crops import Crop, CropRequirement
from app.models.soil import SoilRecord
from app.models.weather import WeatherRecord, HistoricalWeather
from app.models.ml import MLModelVersion, Prediction
from app.models.advisory import SowingAdvisory, ClimateRiskRecord
from app.models.ops import Notification, AdvisoryReport, AuditLog

__all__ = [
    "User", "FarmerProfile", "District", "Crop", "CropRequirement", "SoilRecord",
    "WeatherRecord", "HistoricalWeather", "MLModelVersion", "Prediction",
    "SowingAdvisory", "ClimateRiskRecord", "Notification", "AdvisoryReport", "AuditLog",
]
