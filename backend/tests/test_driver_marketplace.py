from datetime import date

from app import models
from app.auth import hash_password
from app.routers import driver_marketplace
from .conftest import TestingSessionLocal, register_and_login


def _signup_verified_driver(client, monkeypatch, email="driver@example.com"):
    delivered = {}
    monkeypatch.setattr(driver_marketplace, "send_action_link", lambda **kwargs: delivered.update(kwargs))
    response = client.post("/driver-onboarding/register", json={
        "name": "Independent Driver", "email": email, "password": "long-pass-123", "phone": "+923001234567",
    })
    assert response.status_code == 202
    denied = client.post("/auth/login", data={"username": email, "password": "long-pass-123"})
    assert denied.status_code == 403
    assert "Verify your email" in denied.json()["detail"]
    verified = client.post("/driver-onboarding/verify-email", json={"token": delivered["token"]})
    assert verified.status_code == 200
    login = client.post("/auth/login", data={"username": email, "password": "long-pass-123"})
    assert login.status_code == 200
    assert login.json()["user"]["role"] == "driver"
    assert login.json()["user"]["organization_id"] is None
    return {"Authorization": f"Bearer {login.json()['access_token']}"}, delivered


def test_independent_driver_email_verification_profile_and_super_admin_review(client, monkeypatch):
    headers, _ = _signup_verified_driver(client, monkeypatch)
    state = client.get("/driver-onboarding/me", headers=headers)
    assert state.status_code == 200 and state.json()["email_verified"] is True
    update = client.patch("/driver-onboarding/me/profile", headers=headers, json={
        "license_number": "LIC-12345", "license_expiry": str(date(2030, 1, 1)), "service_area": "Lahore",
    })
    assert update.status_code == 200
    submitted = client.post("/driver-onboarding/me/submit", headers=headers)
    assert submitted.status_code == 200 and submitted.json()["status"] == "pending_review"
    admin = register_and_login(client, "super@example.com", role="super_admin")
    queue = client.get("/admin/driver-reviews", headers=admin)
    assert queue.status_code == 200 and len(queue.json()) == 1
    approved = client.post("/admin/driver-reviews/1", headers=admin, json={"decision": "approve", "identity_checked": True, "license_checked": True, "vehicle_checked": True})
    assert approved.status_code == 200 and approved.json()["status"] == "verified"


def test_driver_email_token_is_one_use_and_never_returned(client, monkeypatch):
    headers, delivered = _signup_verified_driver(client, monkeypatch, "once@example.com")
    assert "token" not in client.post("/driver-onboarding/register", json={
        "name": "Independent Driver", "email": "once@example.com", "password": "long-pass-123", "phone": "+923001234567",
    }).json()
    again = client.post("/driver-onboarding/verify-email", json={"token": delivered["token"]})
    assert again.status_code == 400
    assert client.get("/driver-onboarding/me", headers=headers).status_code == 200


def test_unverified_driver_cannot_publish_and_owner_can_after_review(client, monkeypatch):
    headers, _ = _signup_verified_driver(client, monkeypatch, "listing@example.com")
    vehicle = client.post("/marketplace/vehicles", headers=headers, json={
        "plate_number": "LHR-123", "model": "Van X", "capacity": 12,
    })
    assert vehicle.status_code == 201
    listing = client.post("/marketplace/service-listings", headers=headers, json={
        "title": "Morning school route", "vehicle_id": vehicle.json()["id"], "pickup_area": "North",
        "destination_area": "Campus", "distance_km": 9.5, "available_seats": 8,
        "service_days": ["Mon", "Tue", "Wed", "Thu", "Fri"], "departure_time": "07:30",
        "return_time": "14:30", "monthly_fare": 12000,
    })
    assert listing.status_code == 201 and listing.json()["status"] == "draft"
    denied = client.patch(f"/marketplace/service-listings/{listing.json()['id']}/status", headers=headers, json={"status": "active"})
    assert denied.status_code == 403
    client.patch("/driver-onboarding/me/profile", headers=headers, json={
        "license_number": "LIC-998", "license_expiry": "2030-01-01", "service_area": "Lahore",
    })
    assert client.post("/driver-onboarding/me/submit", headers=headers).status_code == 200
    admin = register_and_login(client, "super2@example.com", role="super_admin")
    assert client.post("/admin/driver-reviews/1", headers=admin, json={"decision": "approve", "identity_checked": True, "license_checked": True, "vehicle_checked": True}).status_code == 200
    activated = client.patch(f"/marketplace/service-listings/{listing.json()['id']}/status", headers=headers, json={"status": "active"})
    assert activated.status_code == 200 and activated.json()["status"] == "active"
    outsider = register_and_login(client, "driver2@example.com", role="driver")
    assert client.patch(f"/marketplace/service-listings/{listing.json()['id']}/status", headers=outsider, json={"status": "inactive"}).status_code == 404


def test_membership_invitation_acceptance_is_separate_from_driver_tenant(client, monkeypatch):
    driver_headers, _ = _signup_verified_driver(client, monkeypatch, "member@example.com")
    db = TestingSessionLocal()
    try:
        organization = models.Organization(name="Example Fleet", type=models.OrganizationType.company, is_active=True)
        db.add(organization); db.flush()
        manager = models.User(name="Fleet Admin", email="fleet@example.com", hashed_password=hash_password("password-123"), role=models.UserRole.organization_admin, organization_id=organization.id)
        other = models.Organization(name="Other Fleet", type=models.OrganizationType.company, is_active=True)
        db.add_all([manager, other]); db.commit(); org_id=organization.id; other_id=other.id
    finally:
        db.close()
    login = client.post("/auth/login", data={"username": "fleet@example.com", "password": "password-123"})
    manager_headers = {"Authorization": "Bearer " + login.json()["access_token"]}
    invite = client.post(f"/organizations/{org_id}/driver-invitations", headers=manager_headers, json={"email": "member@example.com", "can_view_assigned_work": True})
    assert invite.status_code == 201 and invite.json()["status"] == "invited"
    mine = client.get("/driver-memberships/me", headers=driver_headers)
    assert mine.status_code == 200 and mine.json()[0]["status"] == "invited"
    accepted = client.post(f"/driver-memberships/me/{invite.json()['id']}/respond", headers=driver_headers, json={"accept": True})
    assert accepted.status_code == 200 and accepted.json()["status"] == "active"
    db=TestingSessionLocal()
    try:
        assert db.query(models.User).filter_by(email="member@example.com").one().organization_id is None
        db.add(models.Vehicle(plate_number="LEGACY-NULL", model="Legacy", organization_id=None))
        db.commit()
        assert client.get("/vehicles/", headers=driver_headers).json() == []
        assert client.get(f"/organizations/{other_id}/driver-memberships", headers=manager_headers).status_code == 404
    finally:
        db.close()


def test_fare_recommendation_is_explained_and_advisory(client):
    headers = register_and_login(client, "provider@example.com", role="driver")
    result = client.post("/marketplace/fare-recommendation", headers=headers, json={"distance_km": 10, "service_days_per_week": 5})
    assert result.status_code == 200
    data=result.json()
    assert data["recommended_monthly_fare"] == 21650.0
    assert data["advisory_only"] is True and "4.33" in data["formula"]


def test_driver_email_uses_explicit_development_outbox_only(monkeypatch, tmp_path):
    from app.email_service import send_action_link
    monkeypatch.delenv("GOVAN_SMTP_HOST", raising=False)
    monkeypatch.delenv("GOVAN_SMTP_FROM", raising=False)
    monkeypatch.delenv("GOVAN_SMTP_USERNAME", raising=False)
    monkeypatch.delenv("GOVAN_SMTP_PASSWORD", raising=False)
    monkeypatch.setenv("GOVAN_DRIVER_VERIFICATION_URL", "http://localhost:5173/")
    monkeypatch.setenv("GOVAN_DEV_EMAIL_OUTBOX_DIR", str(tmp_path))
    monkeypatch.setenv("GOVAN_ENV", "development")
    result = send_action_link(kind="driver_email_verification", recipient="driver@example.com", reference="9", token="a-test-one-time-token", contact_name="Test")
    assert result.status == "development_outbox"
    message = next(tmp_path.glob("*.eml")).read_text(encoding="utf-8")
    assert "driver_token=a-test-one-time-token" in message
    monkeypatch.setenv("GOVAN_ENV", "production")
    result = send_action_link(kind="driver_email_verification", recipient="driver@example.com", reference="9", token="another-test-token", contact_name="Test")
    assert result.status == "not_configured"
    assert len(list(tmp_path.glob("*.eml"))) == 1


def test_organization_owned_listing_requires_approved_org_and_scoped_vehicle(client):
    db=TestingSessionLocal()
    try:
        approved=models.Organization(name="Approved Fleet", type=models.OrganizationType.company, is_active=True, verification_status="approved")
        pending=models.Organization(name="Pending Fleet", type=models.OrganizationType.company, is_active=True, verification_status=None)
        db.add_all([approved,pending]); db.flush()
        admin=models.User(name="Approved Manager", email="approved-manager@example.com", hashed_password=hash_password("password-123"), role=models.UserRole.organization_admin, organization_id=approved.id)
        other=models.User(name="Other Manager", email="other-manager@example.com", hashed_password=hash_password("password-123"), role=models.UserRole.organization_admin, organization_id=pending.id)
        vehicle=models.Vehicle(plate_number="ORG-100", model="Fleet Van", capacity=10, status="active", organization_id=approved.id)
        db.add_all([admin,other,vehicle]); db.commit(); vehicle_id=vehicle.id; org_id=approved.id; pending_id=pending.id
    finally:
        db.close()
    admin_login=client.post("/auth/login", data={"username":"approved-manager@example.com","password":"password-123"})
    other_login=client.post("/auth/login", data={"username":"other-manager@example.com","password":"password-123"})
    admin_headers={"Authorization":"Bearer "+admin_login.json()["access_token"]}
    other_headers={"Authorization":"Bearer "+other_login.json()["access_token"]}
    payload={"title":"Fleet school route","organization_id":org_id,"vehicle_id":vehicle_id,"pickup_area":"West","destination_area":"School","distance_km":8,"available_seats":6,"service_days":["Mon","Tue","Wed","Thu","Fri"],"departure_time":"07:00","monthly_fare":15000}
    created=client.post("/marketplace/service-listings", headers=admin_headers, json=payload)
    assert created.status_code==201 and created.json()["status"]=="draft"
    assert client.patch(f"/marketplace/service-listings/{created.json()['id']}/status", headers=admin_headers, json={"status":"active"}).status_code==200
    assert client.get("/marketplace/service-listings/mine", headers=admin_headers).json()[0]["organization_id"]==org_id
    assert client.patch(f"/marketplace/service-listings/{created.json()['id']}/status", headers=other_headers, json={"status":"inactive"}).status_code==404
    payload.update({"organization_id":pending_id,"vehicle_id":vehicle_id})
    assert client.post("/marketplace/service-listings", headers=other_headers, json=payload).status_code==404


def test_guardian_enrollment_requires_inbox_and_grants_no_child_or_org(client, monkeypatch):
    delivered = {}
    monkeypatch.setattr(driver_marketplace, "send_action_link", lambda **kwargs: delivered.update(kwargs))
    email = "independent@example.com"
    assert client.post("/guardian-onboarding/request", json={"email": email}).status_code == 202
    payload = {"name": "Synthetic Guardian", "password": "guardian-pass-123", "token": "wrong" * 8}
    assert client.post("/guardian-onboarding/complete", json=payload).status_code == 400
    payload["token"] = delivered["token"]
    assert client.get("/auth/me", headers={"Authorization": "Bearer " + payload["token"]}).status_code == 401
    assert client.post("/guardian-onboarding/complete", json=payload).status_code == 201
    assert client.post("/guardian-onboarding/complete", json=payload).status_code == 409
    login = client.post("/auth/login", data={"username": email, "password": payload["password"]})
    assert login.status_code == 200
    user = login.json()["user"]
    assert user["role"] == "guardian" and user["organization_id"] is None
    with TestingSessionLocal() as db:
        assert db.query(models.GuardianLink).filter_by(guardian_id=user["id"]).count() == 0
