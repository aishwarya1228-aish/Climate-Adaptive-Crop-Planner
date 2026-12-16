"""Sowing advisory and climate risk models."""
from datetime import date, datetime

from sqlalchemy import JSON, CheckConstraint, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class SowingAdvisory(Base):
    __tablename__ = "sowing_advisories"
    __table_args__ = (
        CheckConstraint("status IN ('favorable','wait','monitor')", name="ck_sowing_status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True)
    district_id: Mapped[int] = mapped_column(Integer, ForeignKey("districts.id"), nullable=False)
    crop_id: Mapped[int] = mapped_column(Integer, ForeignKey("crops.id"), nullable=False)
    recommended_start: Mapped[date] = mapped_column(Date, nullable=False)
    recommended_end: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(10), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    inputs: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)


class ClimateRiskRecord(Base):
    __tablename__ = "climate_risk_records"
    __table_args__ = (
        CheckConstraint(
            "risk_type IN ('drought','excessive_rainfall','heat_stress','temperature_stress','rainfall_variability')",
            name="ck_risk_type",
        ),
        CheckConstraint("severity IN ('low','moderate','high')", name="ck_risk_severity"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True)
    district_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("districts.id"), nullable=True)
    crop_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("crops.id"), nullable=True)
    risk_type: Mapped[str] = mapped_column(String(30), nullable=False)
    severity: Mapped[str] = mapped_column(String(10), nullable=False)
    detail: Mapped[str] = mapped_column(Text, nullable=False)
    data_basis: Mapped[str] = mapped_column(Text, nullable=False)
    precautions: Mapped[dict] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
