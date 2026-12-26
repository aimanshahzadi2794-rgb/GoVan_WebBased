"""Create a separate, local-only SQLite database for manual GoVan flow testing.

Run from backend with: python scripts/flow_test_dataset.py
The existing application and demo databases are never opened or modified.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from datetime import date, timedelta

BACKEND = Path(__file__).resolve().parents[1]
LOCAL = BACKEND / ".local"
DATABASE = LOCAL / "flow-test.sqlite"
PASSWORD = "FlowTest123!"

# Fictional organizations and intermediate stops for local flow testing.
ORGANIZATIONS = (
    ("North", "school", "Johar Town", 31.4697, 74.2728),
    ("South", "university", "Wapda Town", 31.4369, 74.2700),
)


def add_organizations(db, m, password_hash):
    """Add missing fixture organizations without replacing existing test activity."""
    for index, (label, kind, area, lat, lng) in enumerate(ORGANIZATIONS, 1):
        name = f"Flow Test {label} Transport"
        if db.query(m.Organization).filter_by(name=name).first():
            continue
        suffix = label.lower()
        org = m.Organization(
            name=name, type=m.OrganizationType(kind),
            contact_email=f"admin.{suffix}@flow.test", is_active=True,
            verification_status="approved", is_synthetic=True,
            service_areas_text=f"Johar Town; {area}; Lahore",
        )
        db.add(org)
        db.flush()

        def member(role_name, role, **extra):
            row = m.User(name=f"{label} Test {role_name.title()}",
                         email=f"{role_name}.{suffix}@flow.test",
                         hashed_password=password_hash, role=role,
                         organization_id=org.id, is_active=True,
                         is_synthetic=True, **extra)
            db.add(row)
            db.flush()
            return row

        member("admin", m.UserRole.organization_admin)
        vehicle = m.Vehicle(
            plate_number=f"FLOW-TEST-{label.upper()}", model="Test school van",
            capacity=12 + index, status="active", organization_id=org.id,
            is_synthetic=True, odometer_km=10000 + index * 1250,
            insurance_expiry=date.today() + timedelta(days=365),
            fitness_expiry=date.today() + timedelta(days=365),
            permit_expiry=date.today() + timedelta(days=365),
        )
        db.add(vehicle)
        db.flush()
        driver = member("driver", m.UserRole.driver, vehicle_id=vehicle.id,
                        license_number=f"FLOW-LIC-{label}",
                        license_expiry=date.today() + timedelta(days=365))
        student = member("student", m.UserRole.passenger)
        guardian = member("guardian", m.UserRole.guardian)
        db.add(m.GuardianLink(guardian_id=guardian.id, passenger_id=student.id,
                              relationship_label="parent", is_synthetic=True))
        route = m.Route(
            name=f"Flow Test {label} School Loop", organization_id=org.id,
            vehicle_id=vehicle.id, pickup_time="07:15", drop_time="08:00",
            days_of_week=[0, 1, 2, 3, 4], valid_from=date.today(), is_synthetic=True,
        )
        db.add(route)
        db.flush()
        stops = [("Johar Town Test Stop", 31.4697, 74.2728)]
        stops.append(("Wapda Town Test Stop", 31.4369, 74.2700))
        stops.append(("Lahore Test Learning Campus", 31.4691, 74.2670))
        for sequence, (stop_name, stop_lat, stop_lng) in enumerate(stops):
            db.add(m.Stop(route_id=route.id, name=stop_name, lat=stop_lat,
                          lng=stop_lng, sequence=sequence))
        db.add(m.Trip(route_id=route.id, driver_id=driver.id, status="scheduled"))


def extend():
    """Extend only the existing local flow-test database."""
    if not DATABASE.is_file():
        raise SystemExit("Create the flow-test database first.")
    os.environ.update(DATABASE_URL="sqlite:///" + DATABASE.as_posix(),
                      GOVAN_ENV="development", GOVAN_AUTO_CREATE_SCHEMA="0")
    sys.path.insert(0, str(BACKEND))
    from app import models as m
    from app.auth import hash_password
    from app.database import SessionLocal, engine
    with SessionLocal() as db:
        try:
            add_organizations(db, m, hash_password(PASSWORD))
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            engine.dispose()
    print(f"Flow-test organizations are ready in {DATABASE}")


def initialize():
    if DATABASE.exists():
        raise SystemExit(f"Already exists: {DATABASE}\nKeeping your current test data unchanged.")
    LOCAL.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="flow-init-", dir=LOCAL) as directory:
        staging = Path(directory) / "flow-test.sqlite"
        url = "sqlite:///" + staging.as_posix()
        env = os.environ.copy()
        env.update(DATABASE_URL=url, GOVAN_ENV="development", GOVAN_AUTO_CREATE_SCHEMA="0")
        subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            cwd=BACKEND, env=env, check=True,
        )
        # Set the isolated URL before importing the application database module.
        os.environ.update({key: env[key] for key in
                           ("DATABASE_URL", "GOVAN_ENV", "GOVAN_AUTO_CREATE_SCHEMA")})
        sys.path.insert(0, str(BACKEND))
        from app import models as m
        from app.auth import hash_password
        from app.database import SessionLocal, engine

        db = SessionLocal()
        try:
            add_organizations(db, m, hash_password(PASSWORD))
            db.commit()
        finally:
            db.close()
            engine.dispose()
        if DATABASE.exists():
            raise SystemExit("Test database already exists; refusing to replace it.")
        staging.rename(DATABASE)
    print(f"Created {DATABASE}")
    print("Local test accounts: {role}.{organization}@flow.test")
    print(f"Test password: {PASSWORD}")
    print("Search: Johar Town Test Stop -> Lahore Test Learning Campus")


if __name__ == "__main__":
    extend() if "--extend" in sys.argv[1:] else initialize()
