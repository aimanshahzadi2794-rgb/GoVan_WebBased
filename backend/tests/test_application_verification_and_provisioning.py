from datetime import datetime, timedelta, timezone

import pytest

from app import models
from app.auth import hash_action_token, hash_password
from app.email_service import DeliveryResult
from app.routers.organization_applications import public_rate_limiter
from .conftest import TestingSessionLocal, register_and_login


@pytest.fixture(autouse=True)
def clear_public_limiter():
    public_rate_limiter.clear()
    yield
    public_rate_limiter.clear()


def capture_email_links(monkeypatch):
    outbox = []

    def send(**kwargs):
        outbox.append(kwargs)
        return DeliveryResult(status="sent", configured=True)

    monkeypatch.setattr("app.routers.organization_applications.send_action_link", send)
    return outbox


def submit_application(client, email="manager@northstar.example", name="Northstar School"):
    response = client.post("/organization-applications/", json={
        "organization_name": name,
        "organization_type": "school",
        "contact_person_name": "Samira Ali",
        "contact_email": email,
        "contact_phone": "+92 300 1234567",
        "city": "Lahore",
        "address": "12 Canal Road, Lahore",
        "description": "A school applying to coordinate its student transport fleet.",
    })
    assert response.status_code == 202
    db = TestingSessionLocal()
    try:
        application = db.query(models.OrganizationApplication).filter_by(
            contact_email=email.lower(), organization_name=name
        ).one()
        return application.id, application.reference
    finally:
        db.close()


def approve_application(client, application_id, super_admin):
    return client.post(
        f"/organization-applications/{application_id}/approve",
        headers=super_admin,
    )


def test_application_can_be_reviewed_without_email_verification(client, monkeypatch):
    outbox = capture_email_links(monkeypatch)
    application_id, _reference = submit_application(client)
    super_admin = register_and_login(client, "reviewer@example.com", role="super_admin")

    assert outbox == []
    db = TestingSessionLocal()
    try:
        application = db.get(models.OrganizationApplication, application_id)
        assert application.email_verified_at is None
    finally:
        db.close()

    approved = approve_application(client, application_id, super_admin)
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"
    assert approved.json()["organization_id"] is not None

    # Email-verification endpoints have been removed; organization review is
    # controlled by the Super Admin directly.
    assert client.post("/organization-applications/verify-email", json={"token": "x" * 43}).status_code == 404
    assert client.post(
        "/organization-applications/verification/resend",
        json={"reference": _reference, "email": "manager@northstar.example"},
    ).status_code == 404


def test_only_super_admin_can_approve_or_provision(client, monkeypatch):
    outbox = capture_email_links(monkeypatch)
    super_admin = register_and_login(client, "provision-admin@example.com", role="super_admin")
    org_admin = register_and_login(client, "organization-admin@example.com", role="admin")
    application_id, reference = submit_application(client)

    assert approve_application(client, application_id, org_admin).status_code == 403
    assert client.post(
        f"/organization-applications/{application_id}/provision-fleet-manager",
        headers=super_admin,
    ).status_code == 409
    assert approve_application(client, application_id, super_admin).status_code == 200
    assert client.post(
        f"/organization-applications/{application_id}/provision-fleet-manager",
        headers=org_admin,
    ).status_code == 403

    provisioned = client.post(
        f"/organization-applications/{application_id}/provision-fleet-manager",
        headers=super_admin,
    )
    assert provisioned.status_code == 200
    body = provisioned.json()
    assert body["application_reference"] == reference
    assert body["role"] == "fleet_manager"
    assert body["is_active"] is False
    assert body["activation_email_status"] == "sent"
    assert "token" not in body
    activation_token = outbox[-1]["token"]

    assert client.post("/auth/login", data={
        "username": body["email"], "password": "NotTheActivationPassword1",
    }).status_code == 401
    activated = client.post("/organization-applications/activate-fleet-manager", json={
        "token": activation_token, "password": "SecureNewPassword123",
    })
    assert activated.status_code == 200
    assert client.post("/auth/login", data={
        "username": body["email"], "password": "SecureNewPassword123",
    }).status_code == 200

    db = TestingSessionLocal()
    try:
        manager = db.get(models.User, body["user_id"])
        application = db.get(models.OrganizationApplication, application_id)
        assert manager.role == models.UserRole.fleet_manager
        assert manager.organization_id == body["organization_id"]
        assert manager.is_active is True
        assert application.fleet_manager_id == manager.id
        assert db.query(models.User).filter_by(email=body["email"]).count() == 1
    finally:
        db.close()


def test_rejected_application_cannot_be_provisioned(client):
    super_admin = register_and_login(client, "reject-provision-admin@example.com", role="super_admin")
    application_id, _reference = submit_application(client)
    rejected = client.post(
        f"/organization-applications/{application_id}/reject",
        json={"rejection_reason": "Not eligible"},
        headers=super_admin,
    )
    assert rejected.status_code == 200
    assert client.post(
        f"/organization-applications/{application_id}/provision-fleet-manager",
        headers=super_admin,
    ).status_code == 409


def test_duplicate_provisioning_revokes_old_activation_and_activation_is_single_use(client, monkeypatch):
    outbox = capture_email_links(monkeypatch)
    super_admin = register_and_login(client, "idempotent-admin@example.com", role="super_admin")
    application_id, _reference = submit_application(client)
    assert approve_application(client, application_id, super_admin).status_code == 200

    first = client.post(
        f"/organization-applications/{application_id}/provision-fleet-manager",
        headers=super_admin,
    )
    first_token = outbox[-1]["token"]
    second = client.post(
        f"/organization-applications/{application_id}/provision-fleet-manager",
        headers=super_admin,
    )
    second_token = outbox[-1]["token"]
    assert first.status_code == second.status_code == 200
    assert first.json()["user_id"] == second.json()["user_id"]
    assert first_token != second_token
    assert first_token not in str(first.json())
    assert second_token not in str(second.json())

    db = TestingSessionLocal()
    try:
        manager = db.get(models.User, first.json()["user_id"])
        first_record = db.query(models.OrganizationApplicationToken).filter_by(
            token_hash=hash_action_token(first_token)
        ).one()
        assert first_record.revoked_at is not None
    finally:
        db.close()

    assert client.post("/auth/login", data={
        "username": manager.email, "password": "SecureNewPassword123",
    }).status_code == 401
    assert client.post("/organization-applications/activate-fleet-manager", json={
        "token": second_token, "password": "SecureNewPassword123",
    }).status_code == 200
    assert client.post("/auth/login", data={
        "username": manager.email, "password": "SecureNewPassword123",
    }).status_code == 200
    assert client.post("/organization-applications/activate-fleet-manager", json={
        "token": second_token, "password": "AnotherSecurePassword123",
    }).status_code == 400


def test_email_conflict_and_expired_manager_activation_are_safe(client, monkeypatch):
    outbox = capture_email_links(monkeypatch)
    super_admin = register_and_login(client, "collision-admin@example.com", role="super_admin")
    application_id, _reference = submit_application(client)
    assert approve_application(client, application_id, super_admin).status_code == 200

    db = TestingSessionLocal()
    try:
        db.add(models.User(
            name="Pre-existing",
            email="another@northstar.example",
            hashed_password=hash_password("UnrelatedPassword123"),
            role=models.UserRole.passenger,
        ))
        db.commit()
    finally:
        db.close()
    conflict_id, _ = submit_application(
        client, email="another@northstar.example", name="Other Northstar School"
    )
    assert approve_application(client, conflict_id, super_admin).status_code == 200
    assert client.post(
        f"/organization-applications/{conflict_id}/provision-fleet-manager",
        headers=super_admin,
    ).status_code == 409

    provisioned = client.post(
        f"/organization-applications/{application_id}/provision-fleet-manager",
        headers=super_admin,
    )
    assert provisioned.status_code == 200
    activation_token = outbox[-1]["token"]
    db = TestingSessionLocal()
    try:
        token_row = db.query(models.OrganizationApplicationToken).filter_by(
            purpose="fleet_manager_activation"
        ).one()
        token_row.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        db.commit()
    finally:
        db.close()
    expired = client.post("/organization-applications/activate-fleet-manager", json={
        "token": activation_token, "password": "SecureNewPassword123",
    })
    invalid = client.post("/organization-applications/activate-fleet-manager", json={
        "token": "x" * 43, "password": "SecureNewPassword123",
    })
    assert expired.status_code == invalid.status_code == 400
