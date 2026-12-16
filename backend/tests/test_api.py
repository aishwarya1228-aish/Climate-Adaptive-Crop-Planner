"""API and database integration tests (network access monkeypatched away)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services import weather_client  # noqa: E402


def _simulate_weather_outage(monkeypatch):
    def boom(*args, **kwargs):
        raise weather_client.WeatherError("simulated outage")
    monkeypatch.setattr(weather_client, "fetch_current", boom)
    monkeypatch.setattr(weather_client, "fetch_forecast", boom)
    monkeypatch.setattr(weather_client, "fetch_archive_daily", boom)
    monkeypatch.setattr(weather_client, "historical_monthly_totals", boom)


def test_health(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["database"] is True


def test_districts_and_regions(client):
    districts = client.get("/api/v1/districts").json()
    assert len(districts) == 38
    assert any(d["name"] == "Thanjavur" for d in districts)
    assert any(d["name_ta"] == "மதுரை" for d in districts)
    regions = client.get("/api/v1/districts/regions").json()
    assert "Delta" in regions


def test_crops_catalogue(client):
    crops = client.get("/api/v1/crops").json()
    codes = {c["code"] for c in crops}
    assert {"rice", "groundnut", "coconut"} <= codes
    detail = client.get(f"/api/v1/crops/{crops[0]['id']}").json()
    assert detail["requirement"]["ph_min"] > 0
    assert detail["requirement"]["sowing_windows"]


def test_location_validation(client):
    response = client.post("/api/v1/locations/validate", params={"latitude": 10.79, "longitude": 79.13})
    body = response.json()
    assert response.status_code == 200
    assert body["inside_tamil_nadu"] is True
    assert body["nearest_district"]
    outside = client.post("/api/v1/locations/validate", params={"latitude": 28.6, "longitude": 77.2}).json()
    assert outside["inside_tamil_nadu"] is False


def test_profile_update_roundtrip(client, auth_headers, db):
    headers = auth_headers("profile@example.com", "Password123")
    district = client.get("/api/v1/districts", params={"q": "Madurai"}).json()[0]
    put = client.put("/api/v1/users/me/profile", headers=headers,
                     json={"district_id": district["id"], "village": "Melur", "farm_size_acres": 2.5})
    assert put.status_code == 200
    got = client.get("/api/v1/users/me/profile", headers=headers).json()
    assert got["district_id"] == district["id"]
    assert got["village"] == "Melur"


def test_soil_record_crud_and_provenance(client, auth_headers, db):
    headers = auth_headers("soil@example.com", "Password123")
    district = client.get("/api/v1/districts").json()[0]
    payload = {"district_id": district["id"], "source": "measured_lab", "soil_type": "clay loam",
               "ph": 6.8, "nitrogen_kg_ha": 280, "phosphorus_kg_ha": 24,
               "potash_kg_ha": 130, "organic_carbon_pct": 0.6}
    created = client.post("/api/v1/soil/records", headers=headers, json=payload)
    assert created.status_code == 201
    record = created.json()
    assert record["source"] == "measured_lab"

    listed = client.get("/api/v1/soil/records", headers=headers).json()
    assert any(r["id"] == record["id"] for r in listed)
    latest = client.get("/api/v1/soil/records/latest", headers=headers).json()
    assert latest["ph"] == 6.8

    deleted = client.delete(f"/api/v1/soil/records/{record['id']}", headers=headers)
    assert deleted.status_code == 204


def test_recommendations_degrade_without_provider(client, auth_headers, monkeypatch):
    _simulate_weather_outage(monkeypatch)
    headers = auth_headers("rec@example.com", "Password123")
    district = client.get("/api/v1/districts", params={"q": "Salem"}).json()[0]
    response = client.get("/api/v1/recommendations", headers=headers,
                          params={"district_id": district["id"]})
    assert response.status_code == 200
    body = response.json()
    assert body["weather_available"] is False
    assert body["recommendations"]
    top = body["recommendations"][0]
    assert {"crop_name", "score", "label", "factors", "confidence"} <= set(top)
    missing = [f for f in top["factors"] if f["status"] == "missing"]
    assert missing  # absent evidence is surfaced, never assumed


def test_sowing_and_risk_endpoints_offline(client, auth_headers, monkeypatch):
    _simulate_weather_outage(monkeypatch)
    headers = auth_headers("sowing@example.com", "Password123")
    district = client.get("/api/v1/districts", params={"q": "Coimbatore"}).json()[0]
    crops = client.get("/api/v1/crops").json()
    rice = next(c for c in crops if c["code"] == "rice")

    sowing = client.get("/api/v1/sowing", headers=headers,
                        params={"district_id": district["id"], "crop_id": rice["id"]})
    assert sowing.status_code == 200
    body = sowing.json()
    assert body and body[0]["status"] in ("favorable", "wait", "monitor")
    assert body[0]["limitations"]

    risks = client.get("/api/v1/risks", headers=headers,
                        params={"district_id": district["id"], "crop_id": rice["id"]})
    assert risks.status_code == 200
    assert isinstance(risks.json(), list)


def test_pdf_report_generation(client, auth_headers, monkeypatch):
    _simulate_weather_outage(monkeypatch)
    headers = auth_headers("report@example.com", "Password123")
    district = client.get("/api/v1/districts").json()[0]
    response = client.post("/api/v1/reports/advisory", headers=headers,
                           params={"district_id": district["id"]})
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content[:4] == b"%PDF"
    listing = client.get("/api/v1/reports", headers=headers).json()
    assert listing["total"] >= 1


def test_notifications_flow(client, auth_headers):
    headers = auth_headers("notify@example.com", "Password123")
    assert client.get("/api/v1/notifications", headers=headers).status_code == 200
    assert client.get("/api/v1/notifications/unread-count", headers=headers).json()["unread"] == 0


def test_prediction_endpoint_contract(client, auth_headers):
    headers = auth_headers("ml@example.com", "Password123")
    district = client.get("/api/v1/districts").json()[0]
    response = client.post("/api/v1/predictions", headers=headers, json={
        "district_id": district["id"], "season": "Kharif", "soil_ph": 6.5,
        "nitrogen_kg_ha": 300, "phosphorus_kg_ha": 30, "potash_kg_ha": 150,
        "mean_temp_c": 27, "annual_rainfall_mm": 800,
    })
    assert response.status_code in (200, 503)
    if response.status_code == 200:
        body = response.json()
        assert body["predicted_crop"]
        assert body["probability"] >= 0
        listing = client.get("/api/v1/predictions", headers=headers).json()
        assert listing["total"] >= 1


def test_admin_operations(client, db):
    from app.core.security import hash_password
    from app.models import User

    admin = User(email="admin@example.com", hashed_password=hash_password("AdminPass123"),
                 full_name="Admin", role="admin")
    db.add(admin)
    db.commit()
    login = client.post("/api/v1/auth/login", json={"email": "admin@example.com", "password": "AdminPass123"})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    users = client.get("/api/v1/admin/users", headers=headers)
    assert users.status_code == 200
    assert users.json()["total"] >= 1

    analytics = client.get("/api/v1/admin/analytics", headers=headers)
    assert analytics.status_code == 200
    assert analytics.json()["districts"] == 38

    broadcast = client.post("/api/v1/admin/notifications/broadcast", headers=headers,
                            json={"title": "Test advisory", "body": "Monsoon advisory broadcast test."})
    assert broadcast.status_code == 201
    assert broadcast.json()["recipients"] >= 1

    audit = client.get("/api/v1/admin/audit-logs", headers=headers)
    assert audit.status_code == 200
    actions = [row["action"] for row in audit.json()["items"]]
    assert "auth.login" in actions
    assert "admin.broadcast" in actions

    weather_status = client.get("/api/v1/admin/weather-status", headers=headers)
    assert weather_status.status_code == 200
    assert weather_status.json()["provider"] == "Open-Meteo"

    system = client.get("/api/v1/admin/system/health", headers=headers)
    assert system.status_code == 200
    assert system.json()["database_ok"] is True
