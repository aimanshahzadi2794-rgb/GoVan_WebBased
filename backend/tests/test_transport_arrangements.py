from datetime import date, datetime, timedelta, timezone

from app import models as m
from .conftest import TestingSessionLocal, register_and_login


def test_search_request_capacity_and_cancellation(client):
    guardian = register_and_login(client, "guardian@example.com", role="guardian")
    driver = register_and_login(client, "owner@example.com", role="driver")
    outsider = register_and_login(client, "outsider@example.com", role="driver")
    with TestingSessionLocal() as db:
        parent = db.query(m.User).filter_by(email="guardian@example.com").one()
        owner = db.query(m.User).filter_by(email="owner@example.com").one()
        owner.license_expiry = date.today() + timedelta(days=30)
        children = [m.User(name=name, email=f"{name}@example.com", hashed_password="unused",
                           role=m.UserRole.passenger) for name in ("alpha", "beta")]
        db.add_all(children)
        db.add(m.DriverVerificationProfile(user_id=owner.id, status="verified",
                                           email_verified_at=datetime.now(timezone.utc)))
        vehicle = m.Vehicle(plate_number="RECUR-1", model="Test van", capacity=1, owner_user_id=owner.id)
        db.add(vehicle)
        db.flush()
        for child in children:
            db.add(m.GuardianLink(guardian_id=parent.id, passenger_id=child.id, relationship_label="parent"))
        listing = m.ProviderServiceListing(owner_user_id=owner.id, vehicle_id=vehicle.id, title="School van",
                    pickup_area="North", destination_area="Campus", distance_km=4, available_seats=1,
                    service_days="Mon,Tue", departure_time="07:00", monthly_fare=5000, status="active")
        db.add(listing)
        db.commit()
        listing_id = listing.id
        child_ids = [child.id for child in children]

    base = "/marketplace/arrangements"
    search = "/marketplace/discovery?pickup=north&destination=campus&min_fare=4000"
    found = client.get(search).json()
    assert len(found) == 1 and found[0]["available_seats"] == 1
    assert "plate_number" not in found[0] and "owner_user_id" not in found[0]
    payload = dict(listing_id=listing_id, passenger_id=999, pickup="North",
                   destination="Campus", start_date=date.today().isoformat())
    assert client.post(base, json=payload, headers=guardian).status_code == 404
    paths = []
    for child in child_ids:
        payload["passenger_id"] = child
        response = client.post(base, json=payload, headers=guardian)
        assert response.status_code == 201
        paths.append(f"{base}/{response.json()['id']}")
    assert client.post(base, json=payload, headers=guardian).status_code == 409
    assert client.patch(paths[0], json={"status": "accepted"}, headers=outsider).status_code == 404
    assert client.patch(paths[0], json={"status": "accepted"}, headers=driver).status_code == 200
    assert client.get(search).json() == []
    assert client.get(base, headers=driver).json()[1]["passenger_name"] == "alpha"
    assert "passenger_name" not in client.get(base, headers=guardian).json()[1]
    assert client.get(base + "/student", headers=driver).status_code == 403
    child_headers = register_and_login(client, "unrelated-child@example.com", role="passenger")
    assert client.get(base + "/student", headers=child_headers).json() == []
    assert client.get(base, headers=guardian).json()[1]["status"] == "accepted"
    assert client.patch(paths[1], json={"status": "accepted"}, headers=driver).status_code == 409
    assert client.patch(paths[0], json={"status": "cancelled"}, headers=guardian).status_code == 200
    assert client.get(search).json()[0]["available_seats"] == 1
    assert client.patch(paths[1], json={"status": "accepted"}, headers=driver).status_code == 200
