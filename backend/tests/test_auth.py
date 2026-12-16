"""Authentication and authorization integration tests."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.security import hash_password, verify_password  # noqa: E402


def test_password_hash_roundtrip():
    stored = hash_password("S3curePass!")
    assert stored != "S3curePass!"
    assert stored.startswith("pbkdf2_sha256$")
    assert verify_password("S3curePass!", stored)
    assert not verify_password("wrong", stored)
    assert not verify_password("S3curePass!", "garbage")


def test_register_login_refresh_flow(client):
    email = "flow@example.com"
    registered = client.post("/api/v1/auth/register", json={
        "email": email, "password": "Password123", "full_name": "Flow User"})
    assert registered.status_code in (200, 201, 409)
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123"})
    assert login.status_code == 200
    tokens = login.json()
    assert tokens["role"] == "farmer"

    refreshed = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refreshed.status_code == 200

    bad_refresh = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["access_token"]})
    assert bad_refresh.status_code == 401

    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    logout = client.post("/api/v1/auth/logout", headers=headers)
    assert logout.status_code == 204


def test_login_rejects_wrong_password(client):
    response = client.post("/api/v1/auth/login", json={
        "email": "flow@example.com", "password": "WrongPassword"})
    assert response.status_code == 401


def test_register_validates_input(client):
    response = client.post("/api/v1/auth/register", json={
        "email": "not-an-email", "password": "short", "full_name": "X"})
    assert response.status_code == 422


def test_protected_endpoints_require_token(client):
    assert client.get("/api/v1/users/me").status_code == 401
    assert client.get("/api/v1/admin/users").status_code == 401


def test_admin_endpoints_forbid_farmer_role(client, auth_headers):
    headers = auth_headers()
    assert client.get("/api/v1/admin/users", headers=headers).status_code == 403
    assert client.get("/api/v1/admin/analytics", headers=headers).status_code == 403


def test_farmer_cannot_register_admin_role_via_field(client):
    # RegisterIn ignores/pattern-protects the role field to farmer only.
    response = client.post("/api/v1/auth/register", json={
        "email": "roleplay@example.com", "password": "Password123",
        "full_name": "Role Test", "role": "admin"})
    assert response.status_code in (201, 422)
    if response.status_code == 201:
        assert response.json()["role"] == "farmer"
