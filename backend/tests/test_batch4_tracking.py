from app.tracking_intelligence import dbscan
from .conftest import mark_legacy_booking_confirmed, register_and_login
from .test_passenger_live_tracking import _create_route, _start_trip


def test_dbscan_groups_nearby_points_and_marks_noise():
    assert dbscan([(31.5, 74.3), (31.501, 74.3), (31.8, 74.6)], 0.2, 2) == [0, 0, -1]


def test_scoped_attendance_and_sos(client):
    admin = register_and_login(client, "batch4-admin@example.com", role="admin")
    driver = register_and_login(client, "batch4-driver@example.com", role="driver")
    child = register_and_login(client, "batch4-child@example.com")
    route = _create_route(client, admin, "Attendance route", "B4-100")
    booking = client.post("/bookings/", json={"route_id": route["id"]}, headers=child).json()
    trip = _start_trip(client, admin, driver, route)
    mark_legacy_booking_confirmed(booking["id"], trip["id"])
    base = f"/trips/{trip['id']}"
    assert client.get(base + "/manifest", headers=child).status_code == 403
    passenger = client.get(base + "/manifest", headers=driver).json()[0]
    path = base + f"/attendance/{passenger['passenger_id']}"
    assert client.post(path + "/dropped_off", headers=driver).status_code == 409
    for event in ("picked_up", "picked_up", "dropped_off"):
        assert client.post(path + "/" + event, headers=driver).status_code == 200
    notices = client.get("/notifications/", headers=child).json()
    assert sum(row["event_type"] == "picked_up" for row in notices) == 1
    sos = client.post("/alerts/", headers=driver, json={"trip_id": trip["id"]}).json()
    path = f"/alerts/{sos['id']}"
    assert client.patch(path + "/acknowledge", headers=child).status_code == 403
    assert client.patch(path + "/acknowledge", headers=admin).json()["status"] == "acknowledged"
    assert client.patch(path + "/resolve", headers=admin).json()["status"] == "resolved"
