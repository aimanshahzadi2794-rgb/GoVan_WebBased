import pytest
from .conftest import get_test_organization, register_and_login


def test_register_passenger_and_login(client):
    organization = get_test_organization()
    admin = register_and_login(client, "passenger-reviewer@govanmail.dev", role="admin")
    r = client.post("/auth/member-signup", json={
        "name": "Passenger One", "email": "passenger@govanmail.dev", "password": "Passw0rd!",
        "role": "passenger", "organization_id": organization.id,
    })
    assert r.status_code == 202
    assert r.json()["email"] == "passenger@govanmail.dev"
    assert r.json()["role"] == "passenger"

    r = client.post("/auth/login", data={"username": "passenger@govanmail.dev", "password": "Passw0rd!"})
    assert r.status_code == 403
    pending = client.get("/users/member-registration-requests", headers=admin)
    assert pending.status_code == 200
    request_id = pending.json()[0]["id"]
    approved = client.post(
        f"/users/member-registration-requests/{request_id}/approve", headers=admin
    )
    assert approved.status_code == 200
    r = client.post("/auth/login", data={"username": "passenger@govanmail.dev", "password": "Passw0rd!"})
    assert r.status_code == 200
    assert "access_token" in r.json()


def test_register_driver(client):
    organization = get_test_organization()
    admin = register_and_login(client, "driver-reviewer@govanmail.dev", role="admin")
    r = client.post("/auth/member-signup", json={
        "name": "Driver One", "email": "driver@govanmail.dev", "password": "Passw0rd!",
        "role": "driver", "organization_id": organization.id,
    })
    assert r.status_code == 202
    assert r.json()["role"] == "driver"
    request_id = client.get("/users/member-registration-requests", headers=admin).json()[0]["id"]
    assert client.post(
        f"/users/member-registration-requests/{request_id}/approve", headers=admin
    ).status_code == 200
    login = client.post("/auth/login", data={"username": "driver@govanmail.dev", "password": "Passw0rd!"})
    assert login.status_code == 200


def test_only_first_admin_can_register(client):
    first_admin = client.post("/auth/register", json={
        "name": "Admin One", "email": "admin@govanmail.dev", "password": "Passw0rd!", "role": "super_admin"
    })
    assert first_admin.status_code == 201
    assert first_admin.json()["role"] == "super_admin"

    organization_admin = client.post("/auth/register", json={
        "name": "Admin Two", "email": "admin2@govanmail.dev", "password": "Passw0rd!", "role": "admin"
    })
    assert organization_admin.status_code == 403

    second_super_admin = client.post("/auth/register", json={
        "name": "Admin Three", "email": "admin3@govanmail.dev",
        "password": "Passw0rd!", "role": "super_admin",
    })
    assert second_super_admin.status_code == 403

    login = client.post("/auth/login", data={
        "username": "admin@govanmail.dev", "password": "Passw0rd!"
    })
    assert login.status_code == 200


@pytest.mark.xfail(
    strict=True,
    reason=(
        "Security gap: unauthenticated bootstrap registration accepts the caller's "
        "requested super_admin role; replace this with an out-of-band bootstrap flow."
    ),
)
def test_public_bootstrap_cannot_let_caller_claim_super_admin(client):
    response = client.post("/auth/register", json={
        "name": "Untrusted First User",
        "email": "untrusted-first-user@example.com",
        "password": "Passw0rd!",
        "role": "super_admin",
    })

    assert response.status_code == 403


def test_login_wrong_password_rejected(client):
    register_and_login(client, "passenger2@govanmail.dev", role="passenger")
    r = client.post("/auth/login", data={"username": "passenger2@govanmail.dev", "password": "wrong"})
    assert r.status_code == 401


def test_duplicate_email_rejected(client):
    payload = {"name": "A", "email": "dup@govanmail.dev", "password": "Passw0rd!", "role": "super_admin"}
    assert client.post("/auth/register", json=payload).status_code == 201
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
