"""Crop and crop agronomic requirement models."""
from datetime import datetime

from sqlalchemy import JSON, CheckConstraint, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Crop(Base):
    __tablename__ = "crops"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    name_ta: Mapped[str] = mapped_column(String(100), nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False)
    seasons: Mapped[str] = mapped_column(String(100), nullable=False)  # csv: "Kharif,Rabi"
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)

    requirement: Mapped["CropRequirement"] = relationship(back_populates="crop", uselist=False, cascade="all, delete-orphan")


class CropRequirement(Base):
    __tablename__ = "crop_requirements"
    __table_args__ = (
        CheckConstraint("n_level IN ('low','medium','high')", name="ck_cropreq_n"),
        CheckConstraint("p_level IN ('low','medium','high')", name="ck_cropreq_p"),
        CheckConstraint("k_level IN ('low','medium','high')", name="ck_cropreq_k"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    crop_id: Mapped[int] = mapped_column(Integer, ForeignKey("crops.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    ph_min: Mapped[float]
    ph_max: Mapped[float]
    temp_min_c: Mapped[float]
    temp_max_c: Mapped[float]
    rainfall_min_mm: Mapped[int]
    rainfall_max_mm: Mapped[int]
    n_level: Mapped[str] = mapped_column(String(10), nullable=False)
    p_level: Mapped[str] = mapped_column(String(10), nullable=False)
    k_level: Mapped[str] = mapped_column(String(10), nullable=False)
    preferred_soils: Mapped[str] = mapped_column(String(255), nullable=False)  # csv
    sowing_windows: Mapped[dict] = mapped_column(JSON, nullable=False)  # [{season,start_month,end_month,label}]
    duration_days: Mapped[int] = mapped_column(Integer, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    crop: Mapped[Crop] = relationship(back_populates="requirement")
