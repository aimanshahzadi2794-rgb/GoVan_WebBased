from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from fastapi.testclient import TestClient

from app import models
from app.main import app
from .conftest import TEST_ADMIN_BOOTSTRAP_TOKEN, TestingSessionLocal


def test_register_passenger_and_login(client):
    r = client.post("/auth/register", json={
        "name": "Passenger One", "email": "passenger@govanmail.dev", "password": "Passw0rd!", "role": "passenger"
    })
    assert r.status_code == 201
    assert r.json()["email"] == "passenger@govanmail.dev"
    assert r.json()["role"] == "passenger"

    r = client.post("/auth/login", data={"username": "passenger@govanmail.dev", "password": "Passw0rd!"})
    assert r.status_code == 200
    assert "access_token" in r.json()


def test_register_driver(client):
    r = client.post("/auth/register", json={
        "name": "Driver One", "email": "driver@govanmail.dev", "password": "Passw0rd!", "role": "driver"
    })
    assert r.status_code == 201
    assert r.json()["role"] == "driver"


def test_public_registration_cannot_claim_platform_admin(client):
    for role in ("admin", "super_admin"):
        response = client.post("/auth/register", json={
            "name": "Untrusted First User",
            "email": f"untrusted-{role}@example.com",
            "password": "Passw0rd!",
            "role": role,
        })
        assert response.status_code == 403

    db = TestingSessionLocal()
    try:
        assert db.query(models.User).filter(
            models.User.role.in_([models.UserRole.admin, models.UserRole.super_admin])
        ).count() == 0
    finally:
        db.close()


def test_bootstrap_requires_server_secret_and_correct_token(client, monkeypatch):
    payload = {
        "name": "Initial Admin",
        "email": "initial-admin@example.com",
        "password": "Passw0rd!",
    }
    monkeypatch.delenv("GOVAN_ADMIN_BOOTSTRAP_TOKEN", raising=False)
    status = client.get("/auth/bootstrap-status")
    assert status.json() == {
        "needs_first_admin": True,
        "admin_bootstrap_enabled": False,
    }
    disabled = client.post(
        "/auth/bootstrap-admin",
        headers={"X-GoVan-Bootstrap-Token": TEST_ADMIN_BOOTSTRAP_TOKEN},
        json=payload,
    )
    assert disabled.status_code == 503

    monkeypatch.setenv("GOVAN_ADMIN_BOOTSTRAP_TOKEN", TEST_ADMIN_BOOTSTRAP_TOKEN)
    wrong = client.post(
        "/auth/bootstrap-admin",
        headers={"X-GoVan-Bootstrap-Token": "wrong-token-with-enough-length-000"},
        json=payload,
    )
    missing = client.post("/auth/bootstrap-admin", json=payload)
    assert wrong.status_code == missing.status_code == 403
    db = TestingSessionLocal()
    try:
        assert db.query(models.User).count() == 0
    finally:
        db.close()


def test_only_one_admin_can_be_bootstrapped_and_can_login(client, monkeypatch):
    monkeypatch.setenv("GOVAN_ADMIN_BOOTSTRAP_TOKEN", TEST_ADMIN_BOOTSTRAP_TOKEN)
    headers = {"X-GoVan-Bootstrap-Token": TEST_ADMIN_BOOTSTRAP_TOKEN}
    payload = {
        "name": "Admin One",
        "email": "admin@govanmail.dev",
        "password": "Passw0rd!",
    }
    first_admin = client.post("/auth/bootstrap-admin", headers=headers, json=payload)
    assert first_admin.status_code == 201
    assert first_admin.json()["role"] == "super_admin"

    second_admin = client.post(
        "/auth/bootstrap-admin",
        headers=headers,
        json={**payload, "email": "admin2@govanmail.dev"},
    )
    assert second_admin.status_code == 403
    assert client.get("/auth/bootstrap-status").json() == {
        "needs_first_admin": False,
        "admin_bootstrap_enabled": True,
    }

    login = client.post("/auth/login", data={
        "username": "admin@govanmail.dev", "password": "Passw0rd!"
    })
    assert login.status_code == 200


def test_concurrent_bootstrap_requests_create_exactly_one_super_admin(monkeypatch):
    monkeypatch.setenv("GOVAN_ADMIN_BOOTSTRAP_TOKEN", TEST_ADMIN_BOOTSTRAP_TOKEN)
    barrier = Barrier(2)

    def attempt(index):
        with TestClient(app) as concurrent_client:
            barrier.wait(timeout=10)
            return concurrent_client.post(
                "/auth/bootstrap-admin",
                headers={"X-GoVan-Bootstrap-Token": TEST_ADMIN_BOOTSTRAP_TOKEN},
                json={
                    "name": f"Concurrent Admin {index}",
                    "email": f"concurrent-admin-{index}@example.com",
                    "password": "Passw0rd!",
                },
            ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses = sorted(pool.map(attempt, (1, 2)))

    assert statuses == [201, 403]
    db = TestingSessionLocal()
    try:
        assert db.query(models.User).filter_by(role=models.UserRole.super_admin).count() == 1
    finally:
        db.close()


def test_login_wrong_password_rejected(client):
    client.post("/auth/register", json={
        "name": "Passenger One", "email": "passenger2@govanmail.dev", "password": "Passw0rd!", "role": "passenger"
    })
    r = client.post("/auth/login", data={"username": "passenger2@govanmail.dev", "password": "wrong"})
    assert r.status_code == 401


def test_duplicate_email_rejected(client):
    payload = {"name": "A", "email": "dup@govanmail.dev", "password": "Passw0rd!", "role": "passenger"}
    client.post("/auth/register", json=payload)
    r = client.post("/auth/register", json=payload)
    assert r.status_code == 400


def test_me_requires_token(client):
    r = client.get("/auth/me")
    assert r.status_code == 401
from datetime import datetime, timedelta, timezone

from jose import jwt

from app.auth import ALGORITHM, SECRET_KEY




def test_invalid_expired_and_malformed_subject_tokens_are_unauthorized(client):
    expired = jwt.encode(
        {"sub": "1", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
        SECRET_KEY,
        algorithm=ALGORITHM,
    )
    malformed_subject = jwt.encode(
        {"sub": "not-an-integer", "exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
        SECRET_KEY,
        algorithm=ALGORITHM,
    )
    for token in ("not-a-jwt", expired, malformed_subject):
        response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 401


def test_registration_rejects_weak_password(client):
    response = client.post("/auth/register", json={
        "name": "Weak Password", "email": "weak@example.com",
        "password": "short", "role": "passenger",
    })
    assert response.status_code == 422


def test_cors_allows_local_app_but_not_arbitrary_origins(client):
    allowed = client.get("/health", headers={"Origin": "http://localhost:5173"})
    denied = client.get("/health", headers={"Origin": "https://attacker.example"})
    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert denied.headers.get("access-control-allow-origin") is None
