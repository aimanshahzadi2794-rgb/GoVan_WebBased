from datetime import datetime, timedelta, timezone

import pytest

from app import models
from app.email_service import DeliveryResult
from app.auth import hash_action_token, hash_password
from app.routers.organization_applications import public_rate_limiter
from .conftest import TestingSessionLocal, register_and_login


@pytest.fixture(autouse=True)
def clear_public_limiter():
    public_rate_limiter.clear()
    yield
    public_rate_limiter.clear()


def capture_email_links(monkeypatch):
    outbox = []
    monkeypatch.setattr("app.routers.organization_applications.email_delivery_configured", lambda _kind: True)

    def send(**kwargs):
        outbox.append(kwargs)
        return DeliveryResult(status="sent", configured=True)

    monkeypatch.setattr("app.routers.organization_applications.send_action_link", send)
    return outbox


def payload(email="manager@northstar.example", name="Northstar School"):
    return {
        "organization_name": name,
        "organization_type": "school",
        "contact_person_name": "Samira Ali",
        "contact_email": email,
        "contact_phone": "+92 300 1234567",
        "city": "Lahore",
        "address": "12 Canal Road, Lahore",
        "description": "A school applying to coordinate its student transport fleet.",
    }


def submit_application(client, email="manager@northstar.example", name="Northstar School"):
    response = client.post("/organization-applications/", json=payload(email, name))
    assert response.status_code == 202
    db = TestingSessionLocal()
    try:
        application = db.query(models.OrganizationApplication).filter_by(
            contact_email=email.lower(), organization_name=name
        ).one()
        return application.id, application.reference
    finally:
        db.close()


def application_by_id(application_id):
    db = TestingSessionLocal()
    try:
        application = db.get(models.OrganizationApplication, application_id)
        return {
            "id": application.id,
            "reference": application.reference,
            "organization_id": application.organization_id,
            "fleet_manager_id": application.fleet_manager_id,
            "email_verified_at": application.email_verified_at,
            "status": application.status,
        }
    finally:
        db.close()


def verify_email(client, outbox):
    verification_token = outbox[-1]["token"]
    response = client.post("/organization-applications/verify-email", json={"token": verification_token})
    return verification_token, response


def make_approved_application(client, outbox, super_admin, *, email="manager@northstar.example"):
    application_id, reference = submit_application(client, email=email)
    assert outbox[-1]["kind"] == "organization_verification"
    _, verified = verify_email(client, outbox)
    assert verified.status_code == 200
    approval = client.post(
        f"/organization-applications/{application_id}/approve",
        headers=super_admin,
    )
    assert approval.status_code == 200
    return application_id, reference, verified.json()["status_access_token"]


def test_verification_is_single_use_and_status_token_is_hashed_and_scoped(client, monkeypatch):
    outbox = capture_email_links(monkeypatch)
    application_id, reference = submit_application(client)
    verify_token, verified = verify_email(client, outbox)

    assert verified.status_code == 200
    result = verified.json()
    assert result["application"]["reference"] == reference
    assert result["application"]["status"] == "pending"
    status_token = result["status_access_token"]
    assert verify_token not in str(result)
    assert len(status_token) >= 40

    db = TestingSessionLocal()
    try:
        records = db.query(models.OrganizationApplicationToken).all()
        assert all(verify_token not in record.token_hash for record in records)
        assert all(status_token not in record.token_hash for record in records)
        assert any(record.token_hash != verify_token for record in records)
        app = db.get(models.OrganizationApplication, application_id)
        assert app.email_verified_at is not None
        verify_record = db.query(models.OrganizationApplicationToken).filter_by(
            purpose="email_verification"
        ).one()
        assert verify_record.used_at is not None
    finally:
        db.close()

    own_status = client.get(
        f"/organization-applications/{reference}/status",
        headers={"Authorization": f"Bearer {status_token}"},
    )
    assert own_status.status_code == 200
    assert set(own_status.json()) == {"reference", "status", "submitted_at", "last_status_update"}
    assert client.get(f"/organization-applications/{reference}/status").status_code == 401
    db = TestingSessionLocal()
    try:
        status_row = db.query(models.OrganizationApplicationToken).filter_by(
            purpose="applicant_status"
        ).one()
        status_row.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        db.commit()
    finally:
        db.close()
    expired_status = client.get(
        f"/organization-applications/{reference}/status",
        headers={"Authorization": f"Bearer {status_token}"},
    )
    assert expired_status.status_code == 401
    reused = client.post("/organization-applications/verify-email", json={"token": verify_token})
    assert reused.status_code == 400


def test_invalid_expired_and_bruteforced_verification_tokens_are_rejected(client, monkeypatch):
    outbox = capture_email_links(monkeypatch)
    _, _reference = submit_application(client)
    token = outbox[-1]["token"]

    for _ in range(10):
        invalid = client.post(
            "/organization-applications/verify-email",
            json={"token": "x" * 43},
        )
        assert invalid.status_code == 400
        assert invalid.json()["detail"] == "Invalid or expired verification token"
    rate_limited = client.post(
        "/organization-applications/verify-email",
        json={"token": "x" * 43},
    )
    assert rate_limited.status_code == 429

    public_rate_limiter.clear()
    db = TestingSessionLocal()
    try:
        record = db.query(models.OrganizationApplicationToken).filter_by(
            purpose="email_verification"
        ).one()
        record.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        db.commit()
    finally:
        db.close()
    expired = client.post("/organization-applications/verify-email", json={"token": token})
    assert expired.status_code == 400


def test_applicant_status_is_private_and_never_returns_reviewer_reason(client, monkeypatch):
    outbox = capture_email_links(monkeypatch)
    super_admin = register_and_login(client, "status-reviewer@example.com", role="super_admin")
    app_a, ref_a = submit_application(client, "a@northstar.example", "Northstar A")
    _, verified_a = verify_email(client, outbox)
    token_a = verified_a.json()["status_access_token"]
    app_b, ref_b = submit_application(client, "b@northstar.example", "Northstar B")
    _, verified_b = verify_email(client, outbox)
    token_b = verified_b.json()["status_access_token"]

    rejected = client.post(
        f"/organization-applications/{app_a}/reject",
        json={"rejection_reason": "Internal note: request documents before onboarding."},
        headers=super_admin,
    )
    assert rejected.status_code == 200
    own = client.get(
        f"/organization-applications/{ref_a}/status",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    cross = client.get(
        f"/organization-applications/{ref_b}/status",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert own.status_code == 200
    assert own.json()["status"] == "rejected"
    assert "rejection_reason" not in own.json()
    assert "contact_email" not in own.json()
    assert cross.status_code == 401
    assert cross.json() == {"detail": "Unable to access this application"}
    assert client.get(
        "/organization-applications/nonexistent-reference/status",
        headers={"Authorization": f"Bearer {token_b}"},
    ).status_code == 401


def test_resend_endpoint_does_not_disclose_application_or_email_existence(client, monkeypatch):
    capture_email_links(monkeypatch)
    _, reference = submit_application(client)
    existing = client.post(
        "/organization-applications/verification/resend",
        json={"reference": reference, "email": "manager@northstar.example"},
    )
    missing = client.post(
        "/organization-applications/verification/resend",
        json={"reference": "00000000-0000-0000-0000-000000000000", "email": "unknown@example.com"},
    )
    assert existing.status_code == missing.status_code == 202
    assert existing.json() == missing.json()


def test_only_super_admin_can_provision_verified_approved_application(client, monkeypatch):
    outbox = capture_email_links(monkeypatch)
    super_admin = register_and_login(client, "provision-admin@example.com", role="super_admin")
    admin = register_and_login(client, "legacy-admin-provision@example.com", role="legacy_admin")
    application_id, reference = submit_application(client)
    assert client.post(
        f"/organization-applications/{application_id}/approve",
        headers=super_admin,
    ).status_code == 409
    _, verified = verify_email(client, outbox)
    assert verified.status_code == 200

    assert client.post(
        f"/organization-applications/{application_id}/provision-fleet-manager",
        headers=super_admin,
    ).status_code == 409
    assert client.post(
        f"/organization-applications/{application_id}/provision-fleet-manager",
        headers=admin,
    ).status_code == 403

    approved = client.post(f"/organization-applications/{application_id}/approve", headers=super_admin)
    assert approved.status_code == 200
    provisioned = client.post(
        f"/organization-applications/{application_id}/provision-fleet-manager",
        headers=super_admin,
    )
    assert provisioned.status_code == 200
    body = provisioned.json()
    assert body["application_reference"] == reference
    assert body["role"] == "fleet_manager"
    assert body["organization_id"] == approved.json()["organization_id"]
    assert body["is_active"] is False
    assert body["activation_email_status"] == "sent"
    assert "token" not in body

    manager_login = client.post(
        "/auth/login",
        data={"username": body["email"], "password": "NotTheActivationPassword1"},
    )
    assert manager_login.status_code == 401

    db = TestingSessionLocal()
    try:
        manager = db.get(models.User, body["user_id"])
        app = db.get(models.OrganizationApplication, application_id)
        assert manager.role == models.UserRole.fleet_manager
        assert manager.organization_id == approved.json()["organization_id"]
        assert manager.is_active is False
        assert app.fleet_manager_id == manager.id
        assert app.provisioned_by_id is not None
        assert app.provisioned_at is not None
        assert db.query(models.User).filter_by(email=body["email"]).count() == 1
        actions = {event.action for event in db.query(models.ActivityLog).all()}
        assert "organization_application.fleet_manager_provisioned" in actions
        assert "fleet_manager.activation_email_delivery" in actions
    finally:
        db.close()


def test_rejected_application_cannot_be_provisioned(client, monkeypatch):
    outbox = capture_email_links(monkeypatch)
    super_admin = register_and_login(client, "reject-provision-admin@example.com", role="super_admin")
    application_id, _ = submit_application(client)
    verify_email(client, outbox)
    assert client.post(
        f"/organization-applications/{application_id}/reject",
        json={"rejection_reason": "Not eligible"},
        headers=super_admin,
    ).status_code == 200
    assert client.post(
        f"/organization-applications/{application_id}/provision-fleet-manager",
        headers=super_admin,
    ).status_code == 409


def test_duplicate_provisioning_is_idempotent_and_activation_is_single_use(client, monkeypatch):
    outbox = capture_email_links(monkeypatch)
    super_admin = register_and_login(client, "idempotent-admin@example.com", role="super_admin")
    application_id, _reference, status_token = make_approved_application(client, outbox, super_admin)

    first = client.post(
        f"/organization-applications/{application_id}/provision-fleet-manager",
        headers=super_admin,
    )
    first_activation = outbox[-1]["token"]
    second = client.post(
        f"/organization-applications/{application_id}/provision-fleet-manager",
        headers=super_admin,
    )
    second_activation = outbox[-1]["token"]
    assert first.status_code == second.status_code == 200
    assert first.json()["user_id"] == second.json()["user_id"]
    assert first_activation != second_activation
    assert first_activation not in str(first.json())
    assert second_activation not in str(second.json())

    db = TestingSessionLocal()
    try:
        manager = db.get(models.User, first.json()["user_id"])
        assert db.query(models.User).filter_by(
            email="manager@northstar.example",
            role=models.UserRole.fleet_manager,
        ).count() == 1
        first_token_record = db.query(models.OrganizationApplicationToken).filter_by(
            token_hash=hash_action_token(first_activation)
        ).one()
        assert first_token_record.revoked_at is not None
    finally:
        db.close()

    before_activation = client.post(
        "/auth/login",
        data={"username": manager.email, "password": "SecureNewPassword123"},
    )
    assert before_activation.status_code == 401
    activated = client.post(
        "/organization-applications/activate-fleet-manager",
        json={"token": second_activation, "password": "SecureNewPassword123"},
    )
    assert activated.status_code == 200
    login = client.post(
        "/auth/login",
        data={"username": manager.email, "password": "SecureNewPassword123"},
    )
    assert login.status_code == 200
    reused = client.post(
        "/organization-applications/activate-fleet-manager",
        json={"token": second_activation, "password": "AnotherSecurePassword123"},
    )
    assert reused.status_code == 400
    own_status = client.get(
        f"/organization-applications/{_reference}/status",
        headers={"Authorization": f"Bearer {status_token}"},
    )
    assert own_status.status_code == 200


def test_email_conflict_and_expired_manager_activation_are_safe(client, monkeypatch):
    outbox = capture_email_links(monkeypatch)
    super_admin = register_and_login(client, "collision-admin@example.com", role="super_admin")
    application_id, _reference = submit_application(client)
    verify_email(client, outbox)
    assert client.post(
        f"/organization-applications/{application_id}/approve", headers=super_admin
    ).status_code == 200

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
    # Contact email conflict is checked against the same application email;
    # use a separate approved application with that exact email to exercise it.
    conflict_id, _ = submit_application(
        client, email="another@northstar.example", name="Other Northstar School"
    )
    verify_email(client, outbox)
    client.post(f"/organization-applications/{conflict_id}/approve", headers=super_admin)
    conflict = client.post(
        f"/organization-applications/{conflict_id}/provision-fleet-manager",
        headers=super_admin,
    )
    assert conflict.status_code == 409

    # The first application's invitation is separately tested for expiry.
    provisioned = client.post(
        f"/organization-applications/{application_id}/provision-fleet-manager",
        headers=super_admin,
    )
    activation_token = outbox[-1]["token"]
    db = TestingSessionLocal()
    try:
        token_row = db.query(models.OrganizationApplicationToken).filter_by(
            purpose="fleet_manager_activation"
        ).one()
        token_row.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        db.commit()
        manager = db.get(models.User, provisioned.json()["user_id"])
        assert manager.is_active is False
    finally:
        db.close()
    expired = client.post(
        "/organization-applications/activate-fleet-manager",
        json={"token": activation_token, "password": "SecureNewPassword123"},
    )
    assert expired.status_code == 400
    invalid = client.post(
        "/organization-applications/activate-fleet-manager",
        json={"token": "x" * 43, "password": "SecureNewPassword123"},
    )
    assert invalid.status_code == 400
