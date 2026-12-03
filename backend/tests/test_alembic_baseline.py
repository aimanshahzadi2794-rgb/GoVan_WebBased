import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[1]
ROOT = BACKEND.parent
BASELINE = "f9ede49136c8"
HEAD = "f3a7c9d2e610"


def _run(db: Path, *args: str, ok: bool = True):
    env = os.environ.copy()
    env["DATABASE_URL"] = f"sqlite:///{db.as_posix()}"
    result = subprocess.run(
        [sys.executable, "-m", "alembic", *args], cwd=BACKEND,
        env=env, capture_output=True, text=True,
    )
    if ok:
        assert result.returncode == 0, result.stdout + result.stderr
    else:
        assert result.returncode != 0
    return result


def _insert_vehicle(db: Path, plate: str):
    with sqlite3.connect(db) as conn:
        conn.execute(
            """INSERT INTO vehicles
            (plate_number, model, vehicle_type, fuel_type, ownership_type,
             capacity, odometer_km, status)
            VALUES (?, 'Van', 'van', 'petrol', 'internal', 10, 0, 'active')""",
            (plate,),
        )


def test_fresh_baseline_has_global_vehicle_plate_uniqueness_and_safe_downgrade(tmp_path):
    db = tmp_path / "fresh.db"
    _run(db, "upgrade", "head")
    _run(db, "check")
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT version_num FROM alembic_version").fetchone()[0] == HEAD
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert "organization_member_requests" in tables
        assert {"organizations", "users", "vehicles", "routes", "trips"}.issubset(tables)
    _insert_vehicle(db, "UNIQUE-1")
    with pytest.raises(sqlite3.IntegrityError):
        _insert_vehicle(db, "UNIQUE-1")

    # Additive revision downgrade removes only its own schema; baseline refuses data loss.
    _run(db, "downgrade", BASELINE)
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0] == 1
        assert conn.execute("SELECT version_num FROM alembic_version").fetchone()[0] == BASELINE
    _run(db, "downgrade", "base", ok=False)
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0] == 1


def test_revision_graph_has_one_baseline_head():
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "heads"], cwd=BACKEND,
        capture_output=True, text=True, check=True,
    )
    lines = [line for line in result.stdout.splitlines() if line.strip()]
    assert len(lines) == 1
    assert HEAD in lines[0]


def test_trip_service_date_migration_backfills_only_unambiguous_legacy_runs(tmp_path):
    db = tmp_path / "legacy-trip-dates.db"
    _run(db, "upgrade", "c4e7b219a830")
    service_a = "2026-11-29"
    service_b = "2026-11-30"
    with sqlite3.connect(db) as conn:
        driver = conn.execute(
            "INSERT INTO users (name,email,hashed_password,role,is_active,created_at) VALUES (?,?,?,?,?,?)",
            ("Driver", "driver@migration.test", "x", "driver", 1, "2026-11-27 00:00:00"),
        ).lastrowid
        students = [
            conn.execute(
                "INSERT INTO users (name,email,hashed_password,role,is_active,created_at) VALUES (?,?,?,?,?,?)",
                (f"Student {i}", f"student{i}@migration.test", "x", "passenger", 1, "2026-11-27 00:00:00"),
            ).lastrowid
            for i in range(3)
        ]
        route = conn.execute(
            "INSERT INTO routes (name,days_of_week) VALUES (?,?)", ("Route", "[]"),
        ).lastrowid
        trip_one = conn.execute(
            "INSERT INTO trips (route_id,driver_id,status,created_at) VALUES (?,?,?,?)",
            (route, driver, "scheduled", "2026-11-27 00:00:00"),
        ).lastrowid
        trip_two = conn.execute(
            "INSERT INTO trips (route_id,driver_id,status,created_at) VALUES (?,?,?,?)",
            (route, driver, "scheduled", "2026-11-27 00:00:00"),
        ).lastrowid
        for student_id, trip_id, day in (
            (students[0], trip_one, service_a),
            (students[1], trip_one, service_a),
            (students[1], trip_two, service_a),
            (students[2], trip_two, service_b),
        ):
            conn.execute(
                "INSERT INTO bookings (passenger_id,route_id,status,trip_id,service_date) VALUES (?,?,?,?,?)",
                (student_id, route, "confirmed", trip_id, day),
            )
        conn.commit()

    _run(db, "upgrade", HEAD)
    with sqlite3.connect(db) as conn:
        dates = dict(conn.execute("SELECT id, service_date FROM trips"))
        assert dates[trip_one] == service_a
        assert dates[trip_two] is None


def test_readonly_schema_verifier_accepts_backup_copy_and_rejects_drift(tmp_path):
    verifier = BACKEND / "scripts" / "verify_schema.py"
    copied = tmp_path / "legacy-baseline.db"
    expected = tmp_path / "baseline.db"
    _run(expected, "upgrade", BASELINE)
    shutil.copy2(expected, copied)
    with sqlite3.connect(copied) as conn:
        conn.execute("DROP TABLE alembic_version")
        conn.execute(
            "INSERT INTO vehicles (plate_number, model, vehicle_type, fuel_type, ownership_type, capacity, odometer_km, status) "
            "VALUES ('VERIFY-1', 'Van', 'van', 'petrol', 'internal', 10, 0, 'active')"
        )
        conn.commit()
    before = _record_counts(copied)
    result = subprocess.run(
        [sys.executable, str(verifier), str(copied), "--expected-db", str(expected), "--stage", "baseline"],
        cwd=BACKEND, capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr

    altered = tmp_path / "altered.db"
    shutil.copy2(copied, altered)
    with sqlite3.connect(altered) as conn:
        conn.execute("CREATE TABLE unexpected_schema_drift (id INTEGER PRIMARY KEY)")
    result = subprocess.run(
        [sys.executable, str(verifier), str(altered), "--expected-db", str(expected), "--stage", "baseline"], cwd=BACKEND,
        capture_output=True, text=True,
    )
    assert result.returncode == 1
    assert "unexpected_schema_drift" in result.stdout

    assert _record_counts(copied) == before


def _record_counts(db: Path):
    with sqlite3.connect(f"file:{db.resolve().as_posix()}?mode=ro", uri=True) as conn:
        return (
            conn.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0],
            conn.execute("SELECT COUNT(*) FROM bookings").fetchone()[0],
            conn.execute("PRAGMA foreign_key_check").fetchall(),
        )
