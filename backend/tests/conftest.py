"""Shared pytest fixtures: isolated SQLite backend with seeded reference data."""
import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

TEST_DB = BACKEND_DIR / "test_agroclimate.db"

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB}"
os.environ["JWT_SECRET"] = "test-secret-not-for-production"
os.environ["ML_ARTIFACTS_DIR"] = str(BACKEND_DIR.parent / "ml" / "artifacts")
os.environ["WEATHER_TIMEOUT_SECONDS"] = "1"

if TEST_DB.exists():
    TEST_DB.unlink()

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db.session import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402  (startup seeds the SQLite database)


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def auth_headers(client):
    def _make(email: str = "farmer@example.com", password: str = "Password123"):
        response = client.post("/api/v1/auth/register", json={
            "email": email, "password": password, "full_name": "Test Farmer",
        })
        if response.status_code == 409:
            response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
        token = response.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}
    return _make
