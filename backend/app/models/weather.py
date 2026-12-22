"""Weather cache and historical climate models."""
from datetime import datetime

from sqlalchemy import JSON, CheckConstraint, DateTime, Float, ForeignKey, Index, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class WeatherRecord(Base):
    __tablename__ = "weather_records"
    __table_args__ = (
        CheckConstraint("kind IN ('current','forecast')", name="ck_weather_kind"),
        Index("ix_weather_cache", "district_id", "kind", "fetched_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    district_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("districts.id"), nullable=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    kind: Mapped[str] = mapped_column(String(10), nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    observed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class HistoricalWeather(Base):
    """Monthly aggregates computed from the Open-Meteo archive API (reanalysis)."""

    __tablename__ = "historical_weather"
    __table_args__ = (
        UniqueConstraint("district_id", "year", "month", name="uq_hist_month"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    district_id: Mapped[int] = mapped_column(Integer, ForeignKey("districts.id"), index=True, nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    month: Mapped[int] = mapped_column(Integer, nullable=False)
    avg_temp_c: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_precip_mm: Mapped[float | None] = mapped_column(Float, nullable=True)
    sample_days: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    source: Mapped[str] = mapped_column(String(50), nullable=False, default="open-meteo-archive")
    fetched_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
