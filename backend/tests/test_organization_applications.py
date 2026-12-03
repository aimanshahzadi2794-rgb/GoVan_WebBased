import pytest

from .conftest import TestingSessionLocal, register_and_login
from app import models


@pytest.fixture(autouse=True)
def reset_public_rate_limiter():
    from app.routers.organization_applications import public_rate_limiter
    public_rate_limiter.clear()
    yield


def application_payload(**updates):
    payload = {
        "organization_name": "Northstar School",
        "organization_type": "school",
        "contact_person_name": "Samira Ali",
        "contact_email": "samira@northstar.example",
        "contact_phone": "+92 300 1234567",
        "city": "Lahore",
        "address": "12 Canal Road, Lahore",
        "description": "A school applying to coordinate its student transport fleet.",
    }
    payload.update(updates)
    return payload


def submit(client, **updates):
    return client.post("/organization-applications/", json=application_payload(**updates))


def application_count():
    db = TestingSessionLocal()
    try:
        return db.query(models.OrganizationApplication).count()
    finally:
        db.close()


def test_public_submission_is_persisted_and_returns_only_safe_reference(client):
    response = submit(client)

    assert response.status_code == 202
    body = response.json()
    assert set(body) == {"message", "email_delivery_configured"}
    assert body["message"] == "Application received. The Super Admin can now review it."
    assert body["email_delivery_configured"] is False
    assert application_count() == 1


def test_invalid_application_fields_are_rejected(client):
    assert submit(client, contact_email="not-an-email").status_code == 422
    assert submit(client, contact_phone="letters-only").status_code == 422
    assert submit(client, organization_name=" ").status_code == 422
    assert application_count() == 0


def test_duplicate_pending_application_is_blocked_but_rejected_can_resubmit(client):
    first = submit(client)
    assert first.status_code == 202
    duplicate = submit(
        client,
        organization_name="  NORTHSTAR SCHOOL ",
        contact_email="SAMIRA@NORTHSTAR.EXAMPLE",
    )
    assert duplicate.status_code == 202
    assert duplicate.json() == first.json()
    assert application_count() == 1

    reviewer = register_and_login(client, "reviewer@example.com", role="super_admin")
    application_id = _application_id_by_email("samira@northstar.example")
    rejected = client.post(
        f"/organization-applications/{application_id}/reject",
        json={"rejection_reason": "Please provide current registration documents."},
        headers=reviewer,
    )
    assert rejected.status_code == 200
    assert submit(client).status_code == 202
    assert application_count() == 2


def test_unauthenticated_users_cannot_list_or_review_applications(client):
    submit(client)
    application_id = _application_id_by_email("samira@northstar.example")
    assert client.get("/organization-applications/").status_code == 401
    assert client.get(f"/organization-applications/{application_id}").status_code == 401
    assert client.post(f"/organization-applications/{application_id}/approve").status_code == 401
    assert client.post(
        f"/organization-applications/{application_id}/reject",
        json={"rejection_reason": "Incomplete application"},
    ).status_code == 401


def test_public_user_cannot_list_or_review_applications(client):
    passenger = register_and_login(client, "applicant@example.com")
    submitted = submit(client)
    application_id = _application_id_by_email("samira@northstar.example")
    assert client.get("/organization-applications/", headers=passenger).status_code == 403
    assert client.get(
        f"/organization-applications/{application_id}", headers=passenger
    ).status_code == 403
    assert client.post(
        f"/organization-applications/{application_id}/approve", headers=passenger
    ).status_code == 403


def test_legacy_admin_cannot_review_applications(client):
    admin = register_and_login(client, "legacy-admin@example.com", role="admin")
    submitted = submit(client)
    application_id = _application_id_by_email("samira@northstar.example")
    assert client.get("/organization-applications/", headers=admin).status_code == 403
    assert client.post(
        f"/organization-applications/{application_id}/approve", headers=admin
    ).status_code == 403
    assert client.post(
        f"/organization-applications/{application_id}/reject",
        json={"rejection_reason": "Not authorized"},
        headers=admin,
    ).status_code == 403


def test_super_admin_can_list_and_inspect_applications(client):
    reviewer = register_and_login(client, "super-reviewer@example.com", role="super_admin")
    submitted = submit(client)
    application_id = _application_id_by_email("samira@northstar.example")

    listed = client.get("/organization-applications/?status=pending", headers=reviewer)
    detail = client.get(f"/organization-applications/{application_id}", headers=reviewer)
    assert listed.status_code == 200
    assert len(listed.json()) == 1
    assert detail.status_code == 200
    assert detail.json()["contact_email"] == "samira@northstar.example"


def test_super_admin_approval_creates_existing_org_and_audit_events(client):
    reviewer = register_and_login(client, "approver@example.com", role="super_admin")
    submitted = submit(client)
    application_id = _application_id_by_email("samira@northstar.example")
    _mark_email_verified(application_id)

    response = client.post(f"/organization-applications/{application_id}/approve", headers=reviewer)

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "approved"
    assert body["reviewed_by_id"] is not None
    assert body["reviewed_at"] is not None
    assert body["organization_id"] is not None
    organization = client.get("/organizations/", headers=reviewer).json()[0]
    assert organization["id"] == body["organization_id"]
    assert organization["name"] == "Northstar School"
    assert organization["verification_status"] == "approved"

    db = TestingSessionLocal()
    try:
        actions = {
            row.action for row in db.query(models.ActivityLog).filter(
                models.ActivityLog.entity_type.in_(["organization", "organization_application"])
            )
        }
        assert "organization.created_from_application" in actions
        assert "organization_application.approved" in actions
        assert "organization_application.submitted" in actions
        # Approval creates an organization only; no manager account is provisioned.
        assert db.query(models.User).filter(
            models.User.organization_id == body["organization_id"],
            models.User.role == models.UserRole.fleet_manager,
        ).count() == 0
    finally:
        db.close()


def test_super_admin_rejection_requires_and_records_reason(client):
    reviewer = register_and_login(client, "rejector@example.com", role="super_admin")
    submitted = submit(client)
    application_id = _application_id_by_email("samira@northstar.example")

    assert client.post(
        f"/organization-applications/{application_id}/reject",
        json={"rejection_reason": "  "},
        headers=reviewer,
    ).status_code == 422
    response = client.post(
        f"/organization-applications/{application_id}/reject",
        json={"rejection_reason": "Missing operating license"},
        headers=reviewer,
    )
    assert response.status_code == 200
    assert response.json()["status"] == "rejected"
    assert response.json()["rejection_reason"] == "Missing operating license"
    assert response.json()["reviewed_by_id"] is not None
    assert response.json()["reviewed_at"] is not None


def test_review_transitions_are_one_way_and_existing_org_conflict_is_safe(client):
    reviewer = register_and_login(client, "transition-reviewer@example.com", role="super_admin")
    submitted = submit(client)
    application_id = _application_id_by_email("samira@northstar.example")
    _mark_email_verified(application_id)

    assert client.post(f"/organization-applications/{application_id}/approve", headers=reviewer).status_code == 200
    assert client.post(f"/organization-applications/{application_id}/approve", headers=reviewer).status_code == 409
    assert client.post(
        f"/organization-applications/{application_id}/reject",
        json={"rejection_reason": "Too late"},
        headers=reviewer,
    ).status_code == 409

    other = submit(client, organization_name="Already Present School")
    other_id = _application_id_by_email("samira@northstar.example", organization_name="Already Present School")
    _mark_email_verified(other_id)
    db = TestingSessionLocal()
    try:
        db.add(models.Organization(
            name="Already Present School",
            type=models.OrganizationType.school,
            contact_email="existing@example.com",
        ))
        db.commit()
    finally:
        db.close()
    assert client.post(f"/organization-applications/{other_id}/approve", headers=reviewer).status_code == 409
    assert client.get(f"/organization-applications/{other_id}", headers=reviewer).json()["status"] == "pending"


def test_submission_activity_log_does_not_expose_application_details(client):
    submitted = submit(client)
    db = TestingSessionLocal()
    try:
        log = db.query(models.ActivityLog).filter_by(
            action="organization_application.submitted"
        ).one()
        assert log.actor_id is None
        app = db.query(models.OrganizationApplication).one()
        assert log.details == {"reference": app.reference}
    finally:
        db.close()


def _application_id_by_email(email, organization_name="Northstar School"):
    db = TestingSessionLocal()
    try:
        return db.query(models.OrganizationApplication.id).filter_by(
            contact_email=email,
            organization_name=organization_name,
        ).scalar()
    finally:
        db.close()


def _mark_email_verified(application_id):
    from datetime import datetime, timezone
    db = TestingSessionLocal()
    try:
        application = db.get(models.OrganizationApplication, application_id)
        application.email_verified_at = datetime.now(timezone.utc)
        db.commit()
    finally:
        db.close()
