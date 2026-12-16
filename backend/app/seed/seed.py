"""Database seeding with verified reference data.

Sources and limitations for every seed dataset are documented in
docs/DATA_SOURCES.md. No measured field values are seeded.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import Crop, CropRequirement, District, FarmerProfile, User

DATA_DIR = Path(__file__).resolve().parent / "data"


def load_json(name: str) -> list[dict]:
    with open(DATA_DIR / name, encoding="utf-8") as fh:
        return json.load(fh)


def seed_reference_data(db: Session) -> dict:
    created = {"districts": 0, "crops": 0}
    for row in load_json("districts.json"):
        exists = db.scalar(select(District).where(District.name == row["name"]))
        if exists:
            continue
        db.add(District(**row))
        created["districts"] += 1
    db.flush()

    for row in load_json("crops.json"):
        if db.scalar(select(Crop).where(Crop.code == row["code"])):
            continue
        req = row.pop("requirement")
        crop = Crop(
            code=row["code"], name=row["name"], name_ta=row["name_ta"],
            category=row["category"], seasons=row["seasons"],
        )
        crop.requirement = CropRequirement(crop=crop, **req)
        db.add(crop)
        created["crops"] += 1
    db.commit()
    return created


def seed_admin(db: Session, email: str, password: str) -> User | None:
    if db.scalar(select(User).where(User.email == email)):
        return None
    admin = User(
        email=email,
        hashed_password=hash_password(password),
        full_name="System Administrator",
        role="admin",
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    return admin


def run_seed(db: Session, admin_email: str | None, admin_password: str | None) -> dict:
    result = seed_reference_data(db)
    if admin_email and admin_password:
        admin = seed_admin(db, admin_email, admin_password)
        result["admin_created"] = bool(admin)
    result["seeded_at"] = datetime.now(timezone.utc).isoformat()
    return result
