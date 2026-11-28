import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app import models
from scripts import import_synthetic_dataset as importer


def _rows():
    return {
        "school": [dict(school_id="SCH1", synthetic_school_name="School Demo", area="Central", latitude="31.5", longitude="74.3", data_source="synthetic")],
        "operator": [dict(operator_id="OP1", synthetic_operator_name="Operator Demo", verification_status="synthetic", service_areas="Central;North", subscription_plan="demo", data_source="synthetic")],
        "parent": [dict(parent_id="P1", synthetic_name="Parent Demo", preferred_pickup_location="Central|31.5,74.3", preferred_dropoff_location="North|31.6,74.4", preferred_time="06:15", booking_status="active", notification_preference="disabled", data_source="synthetic")],
        "student": [dict(student_id="S1", parent_id="P1", school_id="SCH1", pickup_latitude="31.5", pickup_longitude="74.3", pickup_area="Central", destination_latitude="31.6", destination_longitude="74.4", destination_area="North", preferred_pickup_time="06:15", preferred_dropoff_time="14:30", student_status="active_synthetic", assigned_vehicle_id="V1", assigned_route_id="R1", assigned_operator_id="OP1", data_source="synthetic")],
        "vehicle": [dict(vehicle_id="V1", operator_id="OP1", assigned_driver_id="D1", registration_number="DEMO-TEST-1", vehicle_type="van", seating_capacity="12", available_seats="10", vehicle_status="active", data_source="synthetic")],
        "driver": [dict(driver_id="D1", synthetic_name="Driver Demo", assigned_vehicle_id="V1", license_status="valid", availability_status="available", data_source="synthetic")],
        "route": [dict(route_id="R1", origin_area="Central", destination_area="North", origin_latitude="31.5", origin_longitude="74.3", destination_latitude="31.6", destination_longitude="74.4", road_network_distance_km="10.5", estimated_duration_minutes="30", route_geometry="LINESTRING (74.3 31.5, 74.4 31.6)", trip_class="school", route_status="synthetic_planned", assigned_vehicle_id="V1", data_source="synthetic")],
        "stop": [dict(stop_id="STOP1", route_id="R1", stop_area="Central stop", stop_latitude="31.5", stop_longitude="74.3", stop_sequence="1", estimated_arrival_time="06:15", estimated_departure_time="06:17", boarding_count="1", dropoff_count="0", data_source="synthetic")],
        "trip": [dict(trip_id="T1", route_id="R1", vehicle_id="V1", scheduled_start_time="2026-01-05T06:15:00", actual_simulated_start_time="2026-01-05T06:16:00", actual_simulated_arrival_time="2026-01-05T06:45:00", data_source="simulated")],
        "gps": [dict(trip_id="T1", vehicle_id="V1", route_id="R1", timestamp="2026-01-05T06:16:00", latitude="31.5", longitude="74.3", speed_kmh="12.5", heading="90", road_segment_id="seg-1", distance_remaining_km="10.5", trip_status="simulated_in_progress", data_source="simulated")],
        "label": [dict(trip_id="T1", scheduled_start_time="2026-01-05T06:15:00", actual_simulated_start_time="2026-01-05T06:16:00", scheduled_arrival_time="2026-01-05T06:45:00", actual_simulated_arrival_time="2026-01-05T06:45:00", actual_simulated_duration_minutes="29", route_distance_km="10.5", delay_minutes="0", peak_period="true", day_of_week="Monday", data_source="simulated")],
        "booking": [dict(booking_id="B1", parent_id="P1", student_id="S1", operator_id="OP1", vehicle_id="V1", route_id="R1", requested_pickup="Central", requested_dropoff="North", requested_schedule="06:15", booking_status="confirmed", booking_timestamp="2026-01-01T08:00:00", confirmation_timestamp="", monthly_fare="5000", data_source="synthetic")],
    }


def _database(tmp_path):
    path = tmp_path / "import.db"
    engine = create_engine(f"sqlite:///{path.as_posix()}")
    models.Base.metadata.create_all(engine)
    return path, engine


def test_import_is_repeatable_and_preserves_relationships_and_unallocated_bookings(tmp_path, monkeypatch):
    rows = _rows()
    monkeypatch.setattr(importer, "read_rows", lambda: rows)
    path, engine = _database(tmp_path)
    try:
        with Session(engine) as db:
            existing = models.User(name="Existing", email="existing@example.test", hashed_password="unchanged", role=models.UserRole.passenger)
            db.add(existing)
            db.commit()
            existing_id = existing.id

        first = importer.import_dataset(path)
        second = importer.import_dataset(path)
        assert first["status"] == "imported"
        assert first["entities"]["booking"]["inserted"] == 1
        assert second["status"] == "already_imported"
        assert second["mapped"] == sum(map(len, rows.values())) + 1

        with Session(engine) as db:
            assert db.scalar(select(func.count()).select_from(models.User)) == 4
            legacy = db.get(models.User, existing_id)
            assert legacy.email == "existing@example.test" and legacy.hashed_password == "unchanged"
            booking = db.scalar(select(models.Booking).where(models.Booking.is_synthetic.is_(True)))
            assert booking.trip_id is None and booking.service_date is None
            assert booking.status == "pending" and booking.source_status == "confirmed"
            assert booking.passenger.is_synthetic and booking.requested_by.is_synthetic
            trip = db.scalar(select(models.Trip).where(models.Trip.is_simulated.is_(True)))
            assert trip.route_id == booking.route_id
            location = db.scalar(select(models.TripLocation).where(models.TripLocation.is_simulated.is_(True)))
            assert location.trip_id == trip.id and location.speed_kmh == 12.5
            assert db.scalar(select(func.count()).select_from(models.TripLabel)) == 1
            assert db.scalar(select(func.count()).select_from(models.DatasetSourceRow)) == sum(map(len, rows.values()))
            assert db.scalar(select(func.count()).select_from(models.Notification)) == 0
            assert db.scalar(select(func.count()).select_from(models.DatasetImportMap)) == second["mapped"]
    finally:
        engine.dispose()


def test_collision_rolls_back_entire_import(tmp_path, monkeypatch):
    rows = _rows()
    monkeypatch.setattr(importer, "read_rows", lambda: rows)
    path, engine = _database(tmp_path)
    try:
        with Session(engine) as db:
            db.add(models.User(name="Existing", email="p1@synthetic.govan.invalid", hashed_password="keep", role=models.UserRole.guardian))
            db.commit()
        with pytest.raises(ValueError, match="email collision"):
            importer.import_dataset(path)
        with Session(engine) as db:
            assert db.scalar(select(func.count()).select_from(models.Organization)) == 0
            assert db.scalar(select(func.count()).select_from(models.DatasetImportMap)) == 0
            assert db.scalar(select(func.count()).select_from(models.DatasetSourceRow)) == 0
            assert db.scalar(select(func.count()).select_from(models.User)) == 1
    finally:
        engine.dispose()


@pytest.mark.parametrize("failure", ["missing_school", "duplicate_source_id", "gps_mismatch"])
def test_invalid_relationships_and_duplicate_source_identity_roll_back(tmp_path, monkeypatch, failure):
    rows = _rows()
    if failure == "missing_school":
        rows["student"][0]["school_id"] = "MISSING"
    elif failure == "duplicate_source_id":
        rows["school"].append(dict(rows["school"][0]))
    else:
        rows["gps"][0]["vehicle_id"] = "V-other"
    monkeypatch.setattr(importer, "read_rows", lambda: rows)
    path, engine = _database(tmp_path)
    try:
        with pytest.raises(ValueError):
            importer.import_dataset(path, batch_size=1)
        with Session(engine) as db:
            assert db.scalar(select(func.count()).select_from(models.DatasetImportMap)) == 0
            assert db.scalar(select(func.count()).select_from(models.DatasetSourceRow)) == 0
            assert db.scalar(select(func.count()).select_from(models.Organization)) == 0
    finally:
        engine.dispose()


def test_dry_run_rolls_back_rows(tmp_path, monkeypatch):
    monkeypatch.setattr(importer, "read_rows", _rows)
    path, engine = _database(tmp_path)
    try:
        result = importer.import_dataset(path, dry_run=True)
        assert result["status"] == "dry_run_rolled_back"
        with Session(engine) as db:
            assert db.scalar(select(func.count()).select_from(models.DatasetImportMap)) == 0
            assert db.scalar(select(func.count()).select_from(models.User)) == 0
    finally:
        engine.dispose()
