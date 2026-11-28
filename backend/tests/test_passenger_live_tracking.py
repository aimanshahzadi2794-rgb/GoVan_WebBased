from datetime import date, timedelta

from sqlalchemy import text

from .conftest import TestingSessionLocal, mark_legacy_booking_confirmed, models, register_and_login


def _create_route(client, admin_headers, name, plate):
    vehicle = client.post(
        "/vehicles/",
        json={"plate_number": plate, "model": "Van"},
        headers=admin_headers,
    ).json()
    route = client.post(
        "/routes/",
        json={
            "name": name,
            "vehicle_id": vehicle["id"],
            "stops": [
                {"name": "Gate", "lat": 31.52, "lng": 74.35, "sequence": 0},
                {"name": "Library", "lat": 31.53, "lng": 74.36, "sequence": 1},
            ],
        },
        headers=admin_headers,
    ).json()
    return route


def _start_trip(client, admin_headers, driver_headers, route):
    driver_id = client.get("/auth/me", headers=driver_headers).json()["id"]
    trip = client.post(
        "/trips/",
        json={"route_id": route["id"], "driver_id": driver_id},
        headers=admin_headers,
    ).json()
    assert client.post(f"/trips/{trip['id']}/start", headers=driver_headers).status_code == 200
    location = client.post(
        f"/trips/{trip['id']}/location",
        json={"lat": 31.50, "lng": 74.30},
        headers=driver_headers,
    )
    assert location.status_code == 200
    return trip


def test_passenger_tracking_is_scoped_to_confirmed_booked_routes(client):
    admin = register_and_login(client, "live-admin@example.com", role="admin")
    driver = register_and_login(client, "live-driver@example.com", role="driver")
    passenger = register_and_login(client, "live-passenger@example.com")
    other_passenger = register_and_login(client, "live-other-passenger@example.com")

    booked_route = _create_route(client, admin, "Booked route", "LIVE-101")
    unbooked_route = _create_route(client, admin, "Unbooked route", "LIVE-202")
    booking = client.post(
        "/bookings/",
        json={
            "route_id": booked_route["id"],
            "boarding_stop_id": booked_route["stops"][1]["id"],
        },
        headers=passenger,
    )
    assert booking.status_code == 201
    assert booking.json()["boarding_stop_id"] == booked_route["stops"][1]["id"]
    other_booking = client.post(
        "/bookings/",
        json={"route_id": unbooked_route["id"]},
        headers=other_passenger,
    )
    assert other_booking.status_code == 201

    booked_trip = _start_trip(client, admin, driver, booked_route)
    mark_legacy_booking_confirmed(booking.json()["id"], booked_trip["id"])
    _start_trip(client, admin, driver, unbooked_route)

    response = client.get("/trips/active-for-me", headers=passenger)
    assert response.status_code == 200
    trips = response.json()
    assert len(trips) == 1
    assert trips[0]["id"] == booked_trip["id"]
    assert trips[0]["route_name"] == "Booked route"
    assert trips[0]["driver_name"] == "Test User"
    assert trips[0]["vehicle_plate"] == "LIVE-101"
    assert trips[0]["status"] == "active"
    assert trips[0]["boarding_stop_name"] == "Library"
    assert trips[0]["next_stop_name"] == "Gate"
    assert isinstance(trips[0]["eta_minutes"], int)
    assert [stop["name"] for stop in trips[0]["stops"]] == ["Gate", "Library"]

    passenger_trip_list = client.get("/trips/", headers=passenger)
    assert {trip["route_id"] for trip in passenger_trip_list.json()} == {booked_route["id"]}
    other_passenger_id = client.get("/auth/me", headers=other_passenger).json()["id"]
    assert client.get(
        f"/trips/active-for-me?passenger_id={other_passenger_id}",
        headers=passenger,
    ).status_code == 403


def test_guardian_tracking_requires_link_and_only_returns_linked_passenger(client):
    admin = register_and_login(client, "guardian-live-admin@example.com", role="admin")
    driver = register_and_login(client, "guardian-live-driver@example.com", role="driver")
    guardian = register_and_login(client, "guardian-live@example.com", role="guardian")
    linked_passenger = register_and_login(client, "linked-live-passenger@example.com")
    unlinked_passenger = register_and_login(client, "unlinked-live-passenger@example.com")
    linked_passenger_id = client.get("/auth/me", headers=linked_passenger).json()["id"]
    unlinked_passenger_id = client.get("/auth/me", headers=unlinked_passenger).json()["id"]
    guardian_id = client.get("/auth/me", headers=guardian).json()["id"]

    route = _create_route(client, admin, "Guardian route", "GUARD-101")
    booking = client.post(
        "/bookings/",
        json={"route_id": route["id"]},
        headers=linked_passenger,
    )
    assert booking.status_code == 201
    trip = _start_trip(client, admin, driver, route)
    mark_legacy_booking_confirmed(booking.json()["id"], trip["id"])
    linked = client.post(
        f"/users/{linked_passenger_id}/guardians",
        json={"guardian_id": guardian_id, "relationship": "Parent"},
        headers=admin,
    )
    assert linked.status_code == 201

    all_linked = client.get("/trips/active-for-me", headers=guardian)
    assert all_linked.status_code == 200
    assert len(all_linked.json()) == 1
    assert all_linked.json()[0]["id"] == trip["id"]
    assert all_linked.json()[0]["passenger_id"] == linked_passenger_id
    assert client.get(
        f"/trips/active-for-me?passenger_id={linked_passenger_id}",
        headers=guardian,
    ).status_code == 200
    assert client.get(
        f"/trips/active-for-me?passenger_id={unlinked_passenger_id}",
        headers=guardian,
    ).status_code == 403
    assert client.get("/trips/active-for-me", headers=admin).status_code == 403
    assert client.get("/trips/active-for-me").status_code == 401


def test_booking_rejects_boarding_stop_from_another_route(client):
    admin = register_and_login(client, "boarding-stop-admin@example.com", role="admin")
    passenger = register_and_login(client, "boarding-stop-passenger@example.com")
    first_route = _create_route(client, admin, "First boarding route", "BOARD-101")
    second_route = _create_route(client, admin, "Second boarding route", "BOARD-202")
    response = client.post(
        "/bookings/",
        json={
            "route_id": first_route["id"],
            "boarding_stop_id": second_route["stops"][0]["id"],
        },
        headers=passenger,
    )
    assert response.status_code == 400


def test_live_tracking_binds_each_student_and_guardian_to_exact_trip_and_date(client):
    admin = register_and_login(client, "exact-track-admin@example.com", role="admin")
    driver_a = register_and_login(client, "exact-track-driver-a@example.com", role="driver")
    driver_b = register_and_login(client, "exact-track-driver-b@example.com", role="driver")
    student_a = register_and_login(client, "exact-track-student-a@example.com", role="passenger")
    student_b = register_and_login(client, "exact-track-student-b@example.com", role="passenger")
    guardian = register_and_login(client, "exact-track-guardian@example.com", role="guardian")
    ids = {
        "driver_a": client.get("/auth/me", headers=driver_a).json()["id"],
        "driver_b": client.get("/auth/me", headers=driver_b).json()["id"],
        "student_a": client.get("/auth/me", headers=student_a).json()["id"],
        "student_b": client.get("/auth/me", headers=student_b).json()["id"],
        "guardian": client.get("/auth/me", headers=guardian).json()["id"],
    }
    vehicle = client.post(
        "/vehicles/", json={"plate_number": "EXACT-101", "model": "Van", "capacity": 10}, headers=admin,
    ).json()
    route = client.post(
        "/routes/",
        headers=admin,
        json={"name": "Two dated runs", "vehicle_id": vehicle["id"], "stops": [
            {"name": "Pickup", "lat": 31.52, "lng": 74.35, "sequence": 0},
            {"name": "Drop-off", "lat": 31.53, "lng": 74.36, "sequence": 1},
        ]},
    ).json()
    for driver_headers, driver_id in ((driver_a, ids["driver_a"]), (driver_b, ids["driver_b"])):
        assigned = client.patch(
            f"/drivers/{driver_id}/assign", json={"vehicle_id": vehicle["id"]}, headers=admin,
        )
        assert assigned.status_code == 200
    linked = client.post(
        f"/users/{ids['student_a']}/guardians",
        json={"guardian_id": ids["guardian"], "relationship": "Parent"},
        headers=admin,
    )
    assert linked.status_code == 201

    day_a = date.today() + timedelta(days=2)
    day_b = date.today() + timedelta(days=3)
    runs = []
    for student_headers, driver_headers, student_id, day in (
        (student_a, driver_a, ids["student_a"], day_a),
        (student_b, driver_b, ids["student_b"], day_b),
    ):
        trip = client.post(
            "/trips/",
            headers=admin,
            json={"route_id": route["id"], "driver_id": client.get("/auth/me", headers=driver_headers).json()["id"],
                  "service_date": day.isoformat()},
        ).json()
        request = client.post(
            "/bookings/requests",
            headers=student_headers,
            json={"route_id": route["id"], "service_date": day.isoformat(),
                  "boarding_stop_id": route["stops"][0]["id"], "dropoff_stop_id": route["stops"][1]["id"]},
        )
        assert request.status_code == 201, request.text
        approved = client.post(
            f"/bookings/{request.json()['id']}/approve", headers=admin, json={"trip_id": trip["id"]},
        )
        assert approved.status_code == 200, approved.text
        assert approved.json()["service_date"] == day.isoformat()
        assert client.post(f"/trips/{trip['id']}/start", headers=driver_headers).status_code == 200
        runs.append((trip, day))

    assert runs[0][0]["id"] != runs[1][0]["id"]
    assert runs[0][1] != runs[1][1]
    for headers, (expected_trip, expected_day) in ((student_a, runs[0]), (student_b, runs[1])):
        tracking = client.get("/trips/active-for-me", headers=headers)
        assert tracking.status_code == 200
        assert [(item["id"], item["service_date"]) for item in tracking.json()] == [
            (expected_trip["id"], expected_day.isoformat())
        ]
    guardian_tracking = client.get(
        f"/trips/active-for-me?passenger_id={ids['student_a']}", headers=guardian,
    )
    assert guardian_tracking.status_code == 200
    assert [item["id"] for item in guardian_tracking.json()] == [runs[0][0]["id"]]
    assert client.get(
        f"/trips/active-for-me?passenger_id={ids['student_b']}", headers=guardian,
    ).status_code == 403
    assert client.get(f"/trips/{runs[1][0]['id']}", headers=student_a).status_code == 404
    assert {item["id"] for item in client.get("/trips/", headers=student_a).json()} == {runs[0][0]["id"]}

    # Legacy confirmed rows with no service date must not be attached to an
    # active date-less trip by a NULL/NULL match.
    with TestingSessionLocal() as db:
        legacy_trip = models.Trip(
            route_id=route["id"],
            driver_id=ids["driver_a"],
            status="active",
        )
        db.add(legacy_trip)
        db.flush()
        legacy_trip_id = legacy_trip.id
        db.add(models.Booking(
            passenger_id=ids["student_a"],
            route_id=route["id"],
            status="confirmed",
            is_synthetic=False,
            trip_id=legacy_trip.id,
            service_date=None,
        ))
        db.commit()
    exact_only = client.get("/trips/active-for-me", headers=student_a)
    assert [item["id"] for item in exact_only.json()] == [runs[0][0]["id"]]
    assert client.get(f"/trips/{legacy_trip_id}", headers=student_a).status_code == 404
    with TestingSessionLocal() as db:
        assert db.execute(text("PRAGMA foreign_key_check")).all() == []
        assert db.execute(text("PRAGMA integrity_check")).scalar_one() == "ok"
