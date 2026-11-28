from datetime import datetime, time, timedelta, timezone

from app import models
from app.notification_service import notify_if_trip_delayed
from .conftest import TestingSessionLocal, mark_legacy_booking_confirmed, register_and_login


def test_trip_notifications_reach_passengers_and_guardians(client):
    admin = register_and_login(client, "notifications-admin@example.com", role="admin")
    driver = register_and_login(client, "notifications-driver@example.com", role="driver")
    passenger = register_and_login(client, "notifications-passenger@example.com", role="passenger")
    guardian = register_and_login(client, "notifications-guardian@example.com", role="guardian")
    passenger_user = client.get("/auth/me", headers=passenger).json()
    driver_user = client.get("/auth/me", headers=driver).json()
    guardian_user = client.get("/auth/me", headers=guardian).json()

    route = client.post(
        "/routes/",
        json={
            "name": "Notification loop",
            "pickup_time": "23:59",
            "stops": [
                {"name": "Gate", "lat": 31.52, "lng": 74.35, "sequence": 0},
                {"name": "Library", "lat": 31.53, "lng": 74.36, "sequence": 1},
            ],
        },
        headers=admin,
    ).json()
    link = client.post(
        f"/users/{passenger_user['id']}/guardians",
        json={"guardian_id": guardian_user["id"], "relationship": "Parent"},
        headers=admin,
    )
    assert link.status_code == 201
    booking = client.post(
        "/bookings/",
        json={
            "route_id": route["id"],
            "boarding_stop_id": route["stops"][0]["id"],
        },
        headers=passenger,
    )
    assert booking.status_code == 201
    trip = client.post(
        "/trips/",
        json={"route_id": route["id"], "driver_id": driver_user["id"]},
        headers=admin,
    ).json()
    mark_legacy_booking_confirmed(booking.json()["id"], trip["id"])

    started = client.post(f"/trips/{trip['id']}/start", headers=driver)
    assert started.status_code == 200
    for headers in (passenger, guardian):
        notifications = client.get("/notifications/", headers=headers)
        assert notifications.status_code == 200
        assert any(item["event_type"] == "trip_started" for item in notifications.json())

    location = client.post(
        f"/trips/{trip['id']}/location",
        json={"lat": 31.5201, "lng": 74.3501},
        headers=driver,
    )
    assert location.status_code == 200
    for headers in (passenger, guardian):
        notifications = client.get("/notifications/", headers=headers).json()
        assert any(item["event_type"] == "vehicle_approaching" for item in notifications)

    ended = client.post(f"/trips/{trip['id']}/end", headers=driver)
    assert ended.status_code == 200
    for headers in (passenger, guardian):
        notifications = client.get("/notifications/", headers=headers).json()
        assert any(item["event_type"] == "trip_ended" for item in notifications)

    passenger_notifications = client.get("/notifications/", headers=passenger).json()
    unread = next(item for item in passenger_notifications if item["event_type"] == "trip_started")
    marked = client.patch(f"/notifications/{unread['id']}/read", headers=passenger)
    assert marked.status_code == 200
    assert marked.json()["read_at"] is not None
    assert client.patch(f"/notifications/{unread['id']}/read", headers=guardian).status_code == 404


def test_delayed_trip_notifies_driver_passenger_and_guardian(client):
    admin = register_and_login(client, "delay-admin@example.com", role="admin")
    driver = register_and_login(client, "delay-driver@example.com", role="driver")
    passenger = register_and_login(client, "delay-passenger@example.com", role="passenger")
    guardian = register_and_login(client, "delay-guardian@example.com", role="guardian")
    driver_user = client.get("/auth/me", headers=driver).json()
    passenger_user = client.get("/auth/me", headers=passenger).json()
    guardian_user = client.get("/auth/me", headers=guardian).json()
    pickup = (datetime.now().astimezone() - timedelta(minutes=12)).strftime("%H:%M")
    route = client.post(
        "/routes/",
        json={"name": "Delayed route", "pickup_time": pickup},
        headers=admin,
    ).json()
    client.post(
        f"/users/{passenger_user['id']}/guardians",
        json={"guardian_id": guardian_user["id"], "relationship": "Parent"},
        headers=admin,
    )
    booking=client.post("/bookings/", json={"route_id": route["id"]}, headers=passenger).json()
    trip=client.post(
        "/trips/",
        json={"route_id": route["id"], "driver_id": driver_user["id"]},
        headers=admin,
    ).json()
    mark_legacy_booking_confirmed(booking["id"],trip["id"])

    for headers in (driver, passenger, guardian):
        notifications = client.get("/notifications/", headers=headers)
        assert notifications.status_code == 200
        assert any(item["event_type"] == "trip_delayed" for item in notifications.json())


def test_on_time_active_trip_is_not_marked_delayed(client):
    admin = register_and_login(client, "ontime-admin@example.com", role="admin")
    driver = register_and_login(client, "ontime-driver@example.com", role="driver")
    driver_user = client.get("/auth/me", headers=driver).json()
    route = client.post(
        "/routes/",
        json={"name": "On-time route", "pickup_time": "09:00"},
        headers=admin,
    ).json()
    trip = client.post(
        "/trips/",
        json={"route_id": route["id"], "driver_id": driver_user["id"]},
        headers=admin,
    ).json()
    local_tz = datetime.now().astimezone().tzinfo
    scheduled = datetime.combine(
        datetime.now().astimezone().date(),
        time(9, 0),
    ).replace(tzinfo=local_tz)
    db = TestingSessionLocal()
    try:
        trip_record = db.get(models.Trip, trip["id"])
        trip_record.status = "active"
        trip_record.started_at = scheduled.astimezone(timezone.utc)
        db.commit()
        notify_if_trip_delayed(
            db,
            trip_record,
            current=scheduled + timedelta(minutes=30),
        )
        db.commit()
        assert db.query(models.Notification).filter(
            models.Notification.event_type == "trip_delayed"
        ).count() == 0
    finally:
        db.close()


def test_sos_alert_notifies_trip_passengers_guardians_and_tracks_mine(client):
    admin = register_and_login(client, "sos-notify-admin@example.com", role="admin")
    driver = register_and_login(client, "sos-notify-driver@example.com", role="driver")
    passenger = register_and_login(client, "sos-notify-passenger@example.com", role="passenger")
    guardian = register_and_login(client, "sos-notify-guardian@example.com", role="guardian")
    driver_user = client.get("/auth/me", headers=driver).json()
    passenger_user = client.get("/auth/me", headers=passenger).json()
    guardian_user = client.get("/auth/me", headers=guardian).json()
    route = client.post("/routes/", json={"name": "SOS route"}, headers=admin).json()
    client.post(
        f"/users/{passenger_user['id']}/guardians",
        json={"guardian_id": guardian_user["id"], "relationship": "Parent"},
        headers=admin,
    )
    booking=client.post("/bookings/", json={"route_id": route["id"]}, headers=passenger).json()
    trip = client.post(
        "/trips/",
        json={"route_id": route["id"], "driver_id": driver_user["id"]},
        headers=admin,
    ).json()
    mark_legacy_booking_confirmed(booking["id"],trip["id"])
    client.post(f"/trips/{trip['id']}/start", headers=driver)

    alert_response = client.post(
        "/alerts/",
        json={"trip_id": trip["id"], "lat": 31.5, "lng": 74.3},
        headers=passenger,
    )
    assert alert_response.status_code == 201
    alert = alert_response.json()
    assert alert["status"] == "open"

    own_alerts = client.get("/alerts/mine", headers=passenger)
    assert own_alerts.status_code == 200
    assert [item["id"] for item in own_alerts.json()] == [alert["id"]]
    assert client.get("/alerts/mine", headers=driver).json() == []
    for headers in (guardian, driver, admin):
        notifications = client.get("/notifications/", headers=headers)
        assert any(item["event_type"] == "sos" for item in notifications.json())

    assert client.get("/alerts/mine", headers=admin).status_code == 403
    unrelated_passenger = register_and_login(
        client,
        "sos-unrelated@example.com",
        role="passenger",
    )
    assert client.get("/alerts/mine", headers=unrelated_passenger).json() == []
    assert client.get("/notifications/").status_code == 401
    passenger_notification = next(
        item for item in client.get("/notifications/", headers=passenger).json()
        if item["event_type"] == "trip_started"
    )
    assert client.patch(
        f"/notifications/{passenger_notification['id']}/read",
        headers=unrelated_passenger,
    ).status_code == 404
    assert client.post(
        "/alerts/",
        json={"trip_id": trip["id"]},
        headers=register_and_login(client, "sos-outsider@example.com", role="passenger"),
    ).status_code == 403
    resolved = client.patch(f"/alerts/{alert['id']}/resolve", headers=admin)
    assert resolved.status_code == 200
    refreshed_alert = client.get("/alerts/mine", headers=passenger).json()[0]
    assert refreshed_alert["status"] == "resolved"


def test_trip_notifications_and_approaching_alerts_only_target_exact_run_date(client):
    from datetime import date, timedelta

    admin = register_and_login(client, "exact-notify-admin@example.com", role="admin")
    drivers = [
        register_and_login(client, f"exact-notify-driver-{suffix}@example.com", role="driver")
        for suffix in ("a", "b")
    ]
    passengers = [
        register_and_login(client, f"exact-notify-student-{suffix}@example.com", role="passenger")
        for suffix in ("a", "b")
    ]
    guardians = [
        register_and_login(client, f"exact-notify-guardian-{suffix}@example.com", role="guardian")
        for suffix in ("a", "b")
    ]
    driver_ids = [client.get("/auth/me", headers=driver).json()["id"] for driver in drivers]
    passenger_ids = [client.get("/auth/me", headers=passenger).json()["id"] for passenger in passengers]
    guardian_ids = [client.get("/auth/me", headers=guardian).json()["id"] for guardian in guardians]
    vehicle = client.post(
        "/vehicles/", json={"plate_number": "EXACT-NOTIFY", "model": "Van", "capacity": 10}, headers=admin,
    ).json()
    route = client.post(
        "/routes/", headers=admin,
        json={"name": "Notification dated runs", "vehicle_id": vehicle["id"], "stops": [
            {"name": "Pickup", "lat": 31.52, "lng": 74.35, "sequence": 0},
            {"name": "Drop-off", "lat": 31.53, "lng": 74.36, "sequence": 1},
        ]},
    ).json()
    for driver_id in driver_ids:
        assert client.patch(
            f"/drivers/{driver_id}/assign", json={"vehicle_id": vehicle["id"]}, headers=admin,
        ).status_code == 200
    trips = []
    for index, day in enumerate((date.today() + timedelta(days=2), date.today() + timedelta(days=3))):
        assert client.post(
            f"/users/{passenger_ids[index]}/guardians",
            json={"guardian_id": guardian_ids[index], "relationship": "Parent"}, headers=admin,
        ).status_code == 201
        trip = client.post(
            "/trips/", headers=admin,
            json={"route_id": route["id"], "driver_id": driver_ids[index], "service_date": day.isoformat()},
        ).json()
        booking = client.post(
            "/bookings/requests", headers=passengers[index],
            json={"route_id": route["id"], "service_date": day.isoformat(),
                  "boarding_stop_id": route["stops"][0]["id"], "dropoff_stop_id": route["stops"][1]["id"]},
        )
        assert booking.status_code == 201, booking.text
        approved = client.post(
            f"/bookings/{booking.json()['id']}/approve", headers=admin, json={"trip_id": trip["id"]},
        )
        assert approved.status_code == 200, approved.text
        trips.append(trip)

    started = client.post(f"/trips/{trips[0]['id']}/start", headers=drivers[0])
    assert started.status_code == 200
    for index in (0, 1):
        passenger_events = [
            event for event in client.get("/notifications/", headers=passengers[index]).json()
            if event["event_type"] == "trip_started"
        ]
        guardian_events = [
            event for event in client.get("/notifications/", headers=guardians[index]).json()
            if event["event_type"] == "trip_started"
        ]
        expected_trip_id = trips[0]["id"] if index == 0 else trips[1]["id"]
        expected = [expected_trip_id] if index == 0 else []
        assert [event["trip_id"] for event in passenger_events] == expected
        assert [event["trip_id"] for event in guardian_events] == expected

    location = client.post(
        f"/trips/{trips[0]['id']}/location", headers=drivers[0],
        json={"lat": 31.52, "lng": 74.35, "accuracy": 8},
    )
    assert location.status_code == 200
    for index in (0, 1):
        for headers in (passengers[index], guardians[index]):
            events = [
                event for event in client.get("/notifications/", headers=headers).json()
                if event["event_type"] == "vehicle_approaching"
            ]
            expected = [trips[0]["id"]] if index == 0 else []
            assert [event["trip_id"] for event in events] == expected

    assert client.post(f"/trips/{trips[1]['id']}/start", headers=drivers[1]).status_code == 200
    for index in (0, 1):
        for headers in (passengers[index], guardians[index]):
            events = [
                event for event in client.get("/notifications/", headers=headers).json()
                if event["event_type"] == "trip_started"
            ]
            assert [event["trip_id"] for event in events] == [trips[index]["id"]]
