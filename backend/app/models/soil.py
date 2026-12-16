"""Soil intelligence models."""
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class SoilRecord(Base):
    __tablename__ = "soil_records"
    __table_args__ = (
        CheckConstraint(
            "source IN ('measured_lab','user_entered','external_sourced','estimated')",
            name="ck_soil_source",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True)
    district_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("districts.id"), index=True, nullable=True)
    source: Mapped[str] = mapped_column(String(30), nullable=False)
    soil_type: Mapped[str] = mapped_column(String(100), nullable=False)
    ph: Mapped[float | None] = mapped_column(Float, nullable=True)
    nitrogen_kg_ha: Mapped[float | None] = mapped_column(Float, nullable=True)
    phosphorus_kg_ha: Mapped[float | None] = mapped_column(Float, nullable=True)
    potash_kg_ha: Mapped[float | None] = mapped_column(Float, nullable=True)
    organic_carbon_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    soil_moisture_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
