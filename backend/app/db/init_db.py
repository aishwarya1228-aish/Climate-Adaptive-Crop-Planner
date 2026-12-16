"""Database initialization helpers (schema creation + seeding)."""
from sqlalchemy import create_engine, text

from app.core.config import settings
from app.db.session import Base, SessionLocal, engine
from app.models import *  # noqa: F401,F403 - register models on metadata
from app.seed.seed import run_seed


def create_schema() -> None:
    Base.metadata.create_all(bind=engine)


def init_database(admin_email: str | None = None, admin_password: str | None = None) -> dict:
    """Create tables (dev/bootstrap path) and seed reference data.

    In production, schema changes are applied with Alembic migrations; this
    path exists for first-run bootstrap and tests.
    """
    create_schema()
    db = SessionLocal()
    try:
        return run_seed(db, admin_email, admin_password)
    finally:
        db.close()


def check_database() -> bool:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


def _url_for_tests(url: str):
    return create_engine(url, pool_pre_ping=True)
