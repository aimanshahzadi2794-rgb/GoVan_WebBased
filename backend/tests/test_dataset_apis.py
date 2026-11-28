from datetime import date, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import models
from app.auth import hash_password
from .conftest import TestingSessionLocal


def _user(db: Session, name, email, role, organization_id, vehicle_id=None):
    user = models.User(
        name=name, email=email, hashed_password=hash_password("Passw0rd!"),
        role=role, organization_id=organization_id, vehicle_id=vehicle_id,
        is_synthetic=True,
    )
    db.add(user)
    db.flush()
    return user


def _tenant(db: Session, suffix: str):
    org = models.Organization(
        name=f"Operator {suffix}", type=models.OrganizationType.fleet_owner,
        is_active=True, is_synthetic=True, verification_status="synthetic",
        service_areas_text="North;Central", subscription_plan="demo",
    )
    school_org = models.Organization(
        name=f"School Org {suffix}", type=models.OrganizationType.school,
        is_active=True, is_synthetic=True,
    )
    db.add_all([org, school_org])
    db.flush()
    manager = _user(db, f"Manager {suffix}", f"manager-{suffix}@test.invalid", models.UserRole.fleet_manager, org.id)
    guardian = _user(db, f"Guardian {suffix}", f"guardian-{suffix}@test.invalid", models.UserRole.guardian, org.id)
    student = _user(db, f"Student {suffix}", f"student-{suffix}@test.invalid", models.UserRole.passenger, org.id)
    vehicle = models.Vehicle(
        plate_number=f"API-{suffix}", model="Van", capacity=1, status="active",
        organization_id=org.id, is_synthetic=True, source_status="active", source_available_seats=1,
    )
    db.add(vehicle)
    db.flush()
    driver = _user(db, f"Driver {suffix}", f"driver-{suffix}@test.invalid", models.UserRole.driver, org.id, vehicle.id)
    db.add(models.DriverDatasetProfile(
        user_id=driver.id, license_status="valid", availability_status="available", data_source="synthetic"
    ))
    school = models.School(
        organization_id=school_org.id, source_id=f"SCH-{suffix}", name=f"School {suffix}",
        area="Central", latitude=31.5, longitude=74.3, data_source="synthetic", is_synthetic=True,
    )
    db.add(school)
    db.flush()
    route = models.Route(
        name=f"Route {suffix}", pickup_time="06:15", drop_time="07:00", days_of_week=[0, 1],
        organization_id=org.id, vehicle_id=vehicle.id, is_synthetic=True,
    )
    db.add(route)
    db.flush()
    stop = models.Stop(route_id=route.id, name="Central stop", lat=31.5, lng=74.3, sequence=1)
    db.add(stop)
    db.flush()
    db.add(models.RouteDatasetDetail(
        route_id=route.id, source_id=f"R-{suffix}", origin_area="Central", destination_area="North",
        origin_latitude=31.5, origin_longitude=74.3, destination_latitude=31.6, destination_longitude=74.4,
        distance_km=10.5, estimated_duration_minutes=30,
        geometry_wkt="LINESTRING (74.3 31.5, 74.4 31.6)", trip_class="school",
        route_status="synthetic_planned", data_source="synthetic_route_on_osm",
    ))
    db.add(models.StopDatasetDetail(
        stop_id=stop.id, source_id=f"S-{suffix}", estimated_arrival_time="06:15",
        estimated_departure_time="06:17", simulated_boarding_count=1,
        simulated_dropoff_count=0, data_source="synthetic",
    ))
    profile = models.StudentTransportProfile(
        user_id=student.id, school_id=school.id, pickup_latitude=31.5, pickup_longitude=74.3,
        pickup_area="Central", destination_latitude=31.6, destination_longitude=74.4,
        destination_area="North", preferred_pickup_time="06:15", preferred_dropoff_time="07:00",
        student_status="active_synthetic", assigned_operator_id=org.id,
        assigned_vehicle_id=vehicle.id, assigned_route_id=route.id, is_synthetic=True,
    )
    db.add_all([profile, models.GuardianLink(
        guardian_id=guardian.id, passenger_id=student.id, relationship_label="guardian", is_synthetic=True,
    )])
    trip = models.Trip(
        route_id=route.id, driver_id=driver.id, status="scheduled", is_simulated=True,
        created_at=datetime(2026, 1, 5, 6, 15),
    )
    db.add(trip)
    db.flush()
    db.add(models.TripDatasetDetail(
        trip_id=trip.id, source_id=f"T-{suffix}", scheduled_start_at=datetime(2026, 1, 5, 6, 15),
        simulated_actual_start_at=datetime(2026, 1, 5, 6, 16),
        simulated_actual_arrival_at=datetime(2026, 1, 5, 6, 45), data_source="simulated",
    ))
    db.add(models.TripLabel(
        trip_id=trip.id, scheduled_start_at=datetime(2026, 1, 5, 6, 15),
        simulated_actual_start_at=datetime(2026, 1, 5, 6, 16),
        scheduled_arrival_at=datetime(2026, 1, 5, 6, 45),
        simulated_actual_arrival_at=datetime(2026, 1, 5, 6, 45), duration_minutes=29,
        route_distance_km=10.5, delay_minutes=0, peak_period=True, day_of_week="Monday", data_source="simulated",
    ))
    for minute in range(3):
        db.add(models.TripLocation(
            trip_id=trip.id, lat=31.5 + minute / 1000, lng=74.3, recorded_at=datetime(2026, 1, 5, 6, minute),
            speed_kmh=10 + minute, heading=90, road_segment_id=f"seg-{minute}",
            distance_remaining_km=10 - minute, is_simulated=True,
        ))
    db.flush()
    return {
        "organization": org, "manager": manager, "guardian": guardian, "student": student,
        "driver": driver, "school": school, "vehicle": vehicle, "route": route, "stop": stop,
        "trip": trip,
    }


def _headers(client, email):
    response = client.post("/auth/login", data={"username": email, "password": "Passw0rd!"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_school_and_student_profile_authorization_and_pagination(client):
    with TestingSessionLocal() as db:
        a, b = _tenant(db, "A"), _tenant(db, "B")
        db.commit()
        ids = {key: value.id for key, value in a.items() if hasattr(value, "id")}
        b_student_id, b_school_id = b["student"].id, b["school"].id

    guardian = _headers(client, "guardian-A@test.invalid")
    manager = _headers(client, "manager-A@test.invalid")
    other_guardian = _headers(client, "guardian-B@test.invalid")
    other_manager = _headers(client, "manager-B@test.invalid")
    self_passenger = _headers(client, "student-A@test.invalid")

    page = client.get("/schools?limit=1&offset=0", headers=guardian)
    assert page.status_code == 200 and len(page.json()["items"]) == 1 and page.json()["total"] == 2
    assert client.get(f"/schools/{ids['school']}", headers=guardian).status_code == 200
    assert client.get("/schools",).status_code == 401

    profiles = client.get("/students/transport-profiles?limit=10", headers=guardian)
    assert [item["student_id"] for item in profiles.json()["items"]] == [ids["student"]]
    assert client.get(f"/students/transport-profiles/{ids['student']}", headers=guardian).status_code == 200
    assert client.get(f"/students/transport-profiles/{b_student_id}", headers=guardian).status_code == 404
    assert [item["student_id"] for item in client.get("/students/transport-profiles", headers=manager).json()["items"]] == [ids["student"]]
    assert client.get(f"/students/transport-profiles/{b_student_id}", headers=other_manager).status_code == 200
    assert client.get(f"/students/transport-profiles/{ids['student']}", headers=other_guardian).status_code == 404
    assert client.get("/students/transport-profiles", headers=self_passenger).json()["total"] == 1
    assert client.get(f"/schools/{b_school_id}", headers=other_guardian).status_code == 200


def test_route_vehicle_driver_and_trip_responses_expose_synthetic_fields(client):
    with TestingSessionLocal() as db:
        a, b = _tenant(db, "A"), _tenant(db, "B")
        db.commit()
        route_id, trip_id, school_id = a["route"].id, a["trip"].id, a["school"].id
        org_id, vehicle_id = a["organization"].id, a["vehicle"].id
    manager = _headers(client, "manager-A@test.invalid")

    route = client.get(f"/routes/{route_id}", headers=manager).json()
    assert route["is_synthetic"] is True
    assert route["distance_km"] == 10.5 and route["estimated_duration_min"] == 30
    assert route["route_geometry_crs"] == "EPSG:4326"
    assert route["route_geometry_wgs84"][0] == {"longitude": 74.3, "latitude": 31.5}
    assert "LINESTRING" not in str(route["route_geometry_wgs84"])
    assert route["stops"][0]["estimated_arrival_time"] == "06:15"
    assert route["stops"][0]["is_simulated"] is True
    assert client.get(f"/routes/{route_id}", headers=_headers(client, "manager-B@test.invalid")).status_code == 404

    vehicle = client.get("/vehicles/?limit=1", headers=manager).json()[0]
    assert vehicle["id"] == vehicle_id and vehicle["is_synthetic"] is True
    drivers = client.get("/drivers/?limit=10", headers=manager).json()
    assert drivers[0]["is_synthetic"] is True
    assert drivers[0]["dataset_license_status"] == "valid"
    organizations = client.get("/organizations/?limit=10", headers=manager).json()
    operator = next(item for item in organizations if item["id"] == org_id)
    assert operator["is_synthetic"] is True and operator["service_areas"] == ["North", "Central"]
    assert client.get("/organizations", headers=_headers(client, "guardian-A@test.invalid")).status_code == 403

    trip = client.get(f"/trips/{trip_id}", headers=manager).json()
    assert trip["is_simulated"] is True
    assert trip["started_at"] is None and trip["ended_at"] is None
    assert trip["simulated_actual_start_at"].startswith("2026-01-05T06:16")
    assert trip["label_duration_minutes"] == 29
    assert client.get(f"/trips/{trip_id}", headers=_headers(client, "manager-B@test.invalid")).status_code == 404
    assert client.get(f"/schools/{school_id}", headers=manager).status_code == 200


def test_guardian_trip_path_is_authorized_bounded_and_time_filterable(client):
    with TestingSessionLocal() as db:
        a, b = _tenant(db, "A"), _tenant(db, "B")
        service_date = date(2026, 1, 5)
        a["trip"].service_date = service_date
        db.add(models.Booking(
            passenger_id=a["student"].id,
            requested_by_user_id=a["guardian"].id,
            route_id=a["route"].id,
            status="confirmed",
            is_synthetic=False,
            trip_id=a["trip"].id,
            service_date=service_date,
        ))
        db.commit()
        trip_a, trip_b = a["trip"].id, b["trip"].id
    guardian_a = _headers(client, "guardian-A@test.invalid")
    manager_b = _headers(client, "manager-B@test.invalid")

    page = client.get(f"/trips/{trip_a}/path?limit=1&offset=1", headers=guardian_a)
    assert page.status_code == 200 and len(page.json()) == 1
    point = page.json()[0]
    assert point["id"] > 0 and point["trip_id"] == trip_a
    assert point["speed_kmh"] == 11 and point["heading"] == 90
    assert point["road_segment_id"] == "seg-1" and point["is_simulated"] is True
    assert point["operational_started_at"] is None
    assert point["scheduled_start_at"].startswith("2026-01-05T06:15")
    filtered = client.get(
        f"/trips/{trip_a}/path?start_at=2026-01-05T06:01:00&end_at=2026-01-05T06:01:00&limit=10",
        headers=guardian_a,
    )
    assert len(filtered.json()) == 1 and filtered.json()[0]["road_segment_id"] == "seg-1"
    assert client.get(f"/trips/{trip_a}/path?limit=1001", headers=guardian_a).status_code == 422
    assert client.get(f"/trips/{trip_a}/path", headers=manager_b).status_code == 404
    assert client.get(f"/trips/{trip_b}/path", headers=guardian_a).status_code == 404


def test_booking_allocation_and_synthetic_capacity_protection(client):
    with TestingSessionLocal() as db:
        a, _b = _tenant(db, "A"), _tenant(db, "B")
        synthetic = models.Booking(
            passenger_id=a["student"].id, requested_by_user_id=a["guardian"].id,
            route_id=a["route"].id, status="confirmed", is_synthetic=True,
            source_status="confirmed", trip_id=None, service_date=None,
        )
        db.add(synthetic)
        db.commit()
        route_id, synthetic_id = a["route"].id, synthetic.id
        student_id, guardian_id = a["student"].id, a["guardian"].id

    manager = _headers(client, "manager-A@test.invalid")
    passenger = _headers(client, "student-A@test.invalid")
    guardian = _headers(client, "guardian-A@test.invalid")
    # An unallocated synthetic row cannot occupy the only seat.
    route = client.get(f"/routes/{route_id}", headers=manager).json()
    assert route["confirmed_bookings"] == 0 and route["seats_left"] == 1
    created = client.post("/bookings/", json={"route_id": route_id}, headers=passenger)
    assert created.status_code == 201
    assert created.json()["allocation_state"] == "legacy_route"
    assert created.json()["is_synthetic"] is False

    manager_rows = client.get("/bookings/?limit=10", headers=manager).json()
    synthetic_row = next(item for item in manager_rows if item["id"] == synthetic_id)
    assert synthetic_row["allocation_state"] == "unallocated"
    assert synthetic_row["trip_id"] is None and synthetic_row["service_date"] is None
    assert synthetic_row["source_status"] == "confirmed" and synthetic_row["is_synthetic"] is True
    assert len(client.get("/bookings/", headers=guardian).json()) == 2
    assert client.get("/bookings/", headers=_headers(client, "guardian-B@test.invalid")).json() == []
    with TestingSessionLocal() as db:
        submitted = db.query(models.Notification).filter(models.Notification.event_type == "booking_submitted").all()
        assert {row.user_id for row in submitted} == {student_id, guardian_id}
        audit = db.query(models.ActivityLog).filter(models.ActivityLog.action == "booking.submitted").all()
        assert len(audit) == 1 and audit[0].entity_id == created.json()["id"]
