"""API v1 router assembly."""
from fastapi import APIRouter

from app.api.v1.endpoints import (
    admin, auth, crops, districts, historical, health, locations, notifications,
    predictions, recommendations, reports, risks, soil, sowing, users, weather,
)

api_router = APIRouter()
for module_router in (
    health.router, auth.router, users.router, districts.router, locations.router, crops.router,
    soil.router, weather.router, recommendations.router, predictions.router,
    sowing.router, risks.router, historical.router, notifications.router,
    reports.router, admin.router,
):
    api_router.include_router(module_router)
