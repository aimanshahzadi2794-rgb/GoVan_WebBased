from concurrent.futures import ThreadPoolExecutor

import pytest
from threading import Barrier

from fastapi.testclient import TestClient

from app import models
from app.main import app
from app.auth import hash_password
from .conftest import TEST_ADMIN_BOOTSTRAP_TOKEN, TestingSessionLocal


def _organization_admin(client):
    db = TestingSessionLocal()
    try:
        organization = models.Organization(
            name="Test School",
            type=models.OrganizationType.school,
            is_active=True,
        )
        db.add(organization)
        db.flush()
        admin = models.User(
            name="Organization Admin",
            email="organization-admin@example.com",
            hashed_password=hash_password("Passw0rd!"),
            role=models.UserRole.organization_admin,
            organization_id=organization.id,
        )
        db.add(admin)
        db.commit()
        organization_id = organization.id
    finally:
        db.close()
    login = client.post("/auth/login", data={
        "username": "organization-admin@example.com", "password": "Passw0rd!",
    })
    assert login.status_code == 200
    return organization_id, {"Authorization": f"Bearer {login.json()['access_token']}"}


@pytest.mark.parametrize("role,email", [
    ("passenger", "passenger@govanmail.dev"),
])
def test_organization_member_signup_requires_approval_before_login(client, role, email):
    organization_id, admin_headers = _organization_admin(client)
    options = client.get("/auth/organization-options")
    assert options.status_code == 200
    assert any(item["id"] == organization_id for item in options.json())

    request = client.post("/auth/member-signup", json={
        "name": f"Test {role.title()}",
        "email": email,
        "password": "Passw0rd!",
        "role": role,
        "organization_id": organization_id,
    })
    assert request.status_code == 202
    pending_login = client.post("/auth/login", data={
        "username": email, "password": "Passw0rd!",
    })
    assert pending_login.status_code == 403

    listed = client.get("/users/member-registration-requests", headers=admin_headers)
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()] == [request.json()["id"]]
    approved = client.post(
        f"/users/member-registration-requests/{request.json()['id']}/approve",
        headers=admin_headers,
    )
    assert approved.status_code == 200
    assert approved.json()["role"] == role
    assert approved.json()["organization_id"] == organization_id

    login = client.post("/auth/login", data={"username": email, "password": "Passw0rd!"})
    assert login.status_code == 200
    assert login.json()["user"]["role"] == role



@pytest.mark.parametrize("role", ["driver", "guardian", "organization_admin", "fleet_manager"])
def test_organization_member_signup_rejects_non_student_roles(client, role):
    organization_id, _ = _organization_admin(client)
    response = client.post("/auth/member-signup", json={
        "name": "Non Student", "email": f"forbidden-{role}@example.com",
        "password": "Passw0rd!", "role": role, "organization_id": organization_id,
    })
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][-1] == "role"


def test_student_institutional_signup_requires_named_organization_selection(client):
    organization_id, admin_headers = _organization_admin(client)
    missing = client.post("/auth/member-signup", json={
        "name": "Student One", "email": "student-missing-org@example.com",
        "password": "Passw0rd!", "role": "passenger",
    })
    assert missing.status_code == 422
    valid = client.post("/auth/member-signup", json={
        "name": "Student One", "email": "student-approved@example.com",
        "password": "Passw0rd!", "role": "passenger", "organization_id": organization_id,
    })
    assert valid.status_code == 202
    assert valid.json()["organization_id"] == organization_id
    assert client.post("/auth/login", data={
        "username": "student-approved@example.com", "password": "Passw0rd!",
    }).status_code == 403
    assert client.get("/users/member-registration-requests", headers=admin_headers).status_code == 200


def test_public_registration_cannot_claim_platform_admin(client):
    for role in ("admin", "super_admin"):
        response = client.post("/auth/register", json={
            "name": "Untrusted First User",
            "email": f"untrusted-{role}@example.com",
            "password": "Passw0rd!",
            "role": role,
        })
        assert response.status_code == (422 if role == "admin" else 403)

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
        "legacy_admin_present": False,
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
        "legacy_admin_present": False,
    }

    login = client.post("/auth/login", data={
        "username": "admin@govanmail.dev", "password": "Passw0rd!"
    })
    assert login.status_code == 200



def test_legacy_admin_is_not_promoted_and_bootstrap_token_recovers_platform_access(client, monkeypatch):
    monkeypatch.setenv("GOVAN_ADMIN_BOOTSTRAP_TOKEN", TEST_ADMIN_BOOTSTRAP_TOKEN)
    db = TestingSessionLocal()
    try:
        legacy = models.User(
            name="Legacy Admin",
            email="legacy-admin@example.com",
            hashed_password=hash_password("Passw0rd!"),
            role=models.UserRole.admin,
            is_active=True,
        )
        db.add(legacy)
        db.commit()
        legacy_id = legacy.id
    finally:
        db.close()

    legacy_login = client.post("/auth/login", data={
        "username": "legacy-admin@example.com", "password": "Passw0rd!",
    })
    assert legacy_login.status_code == 200
    legacy_headers = {"Authorization": f"Bearer {legacy_login.json()['access_token']}"}
    assert client.get("/users/", headers=legacy_headers).status_code == 403
    assert client.get("/auth/bootstrap-status").json() == {
        "needs_first_admin": True,
        "admin_bootstrap_enabled": True,
        "legacy_admin_present": True,
    }

    recovered = client.post(
        "/auth/bootstrap-admin",
        headers={"X-GoVan-Bootstrap-Token": TEST_ADMIN_BOOTSTRAP_TOKEN},
        json={
            "name": "Recovered Super Admin",
            "email": "recovered-super-admin@example.com",
            "password": "Passw0rd!",
        },
    )
    assert recovered.status_code == 201
    assert recovered.json()["role"] == "super_admin"
    assert client.get("/users/", headers=legacy_headers).status_code == 403

    db = TestingSessionLocal()
    try:
        unchanged = db.get(models.User, legacy_id)
        assert unchanged.role == models.UserRole.admin
        assert unchanged.email == "legacy-admin@example.com"
    finally:
        db.close()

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
    organization_id, _ = _organization_admin(client)
    client.post("/auth/member-signup", json={
        "name": "Passenger One", "email": "passenger2@govanmail.dev",
        "password": "Passw0rd!", "role": "passenger", "organization_id": organization_id,
    })
    r = client.post("/auth/login", data={"username": "passenger2@govanmail.dev", "password": "wrong"})
    assert r.status_code == 401


def test_duplicate_pending_member_request_rejected(client):
    organization_id, _ = _organization_admin(client)
    payload = {
        "name": "User A", "email": "dup@govanmail.dev", "password": "Passw0rd!",
        "role": "passenger", "organization_id": organization_id,
    }
    first = client.post("/auth/member-signup", json=payload)
    duplicate = client.post("/auth/member-signup", json=payload)
    assert first.status_code == 202
    assert duplicate.status_code == 409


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


@pytest.mark.parametrize("origin", ["http://localhost:5500", "http://127.0.0.1:5500"])
def test_public_website_origin_5500_can_submit_organization_enrollment(client, origin):
    response = client.options(
        "/organization-applications/",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin
