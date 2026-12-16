"""Centralized application configuration (environment driven)."""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "AgroClimate Intelligence"
    APP_VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api/v1"

    # Database
    DATABASE_URL: str = "sqlite:///./agroclimate.db"

    # Auth
    JWT_SECRET: str = "dev-secret-change-me"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173"

    # Weather
    OPEN_METEO_BASE: str = "https://api.open-meteo.com/v1"
    OPEN_METEO_ARCHIVE_BASE: str = "https://archive-api.open-meteo.com/v1"
    WEATHER_TIMEOUT_SECONDS: int = 15
    WEATHER_CACHE_MINUTES: int = 30

    # ML artifacts
    ML_ARTIFACTS_DIR: str = str((BASE_DIR.parent / "ml" / "artifacts").resolve())

    # Reports
    REPORTS_DIR: str = str(BASE_DIR / "reports")

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
