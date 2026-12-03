import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# Never let importing the ASGI app initialize the repository's default DB.
os.environ.setdefault("GOVAN_AUTO_CREATE_SCHEMA", "0")
TEST_ADMIN_BOOTSTRAP_TOKEN = "test-only-admin-bootstrap-token-32-chars-minimum"
os.environ["GOVAN_ADMIN_BOOTSTRAP_TOKEN"] = TEST_ADMIN_BOOTSTRAP_TOKEN

import pytest
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from app import models
from app.auth import hash_password
from app.database import Base, create_database_engine, get_db
from app.main import app

TEST_DB_PATH = Path(tempfile.mkdtemp(prefix="govan-tests-")) / "test_govan.db"
TEST_DB_URL = f"sqlite:///{TEST_DB_PATH.as_posix()}"
engine = create_database_engine(TEST_DB_URL)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function", autouse=True)
def _fresh_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture
def client():
    return TestClient(app)


def register_and_login(client, email, password="Passw0rd!", role="passenger", name="Test User"):
    if role == "admin":
        # Legacy endpoint tests need an authorized platform principal. Seed a
        # Super Admin explicitly; legacy-admin denial is covered separately.
        db = TestingSessionLocal()
        try:
            db.add(models.User(
                name=name,
                email=email,
                hashed_password=hash_password(password),
                role=models.UserRole.super_admin,
            ))
            db.commit()
        finally:
            db.close()
    elif role == "legacy_admin":
        db = TestingSessionLocal()
        try:
            db.add(models.User(
                name=name,
                email=email,
                hashed_password=hash_password(password),
                role=models.UserRole.admin,
            ))
            db.commit()
        finally:
            db.close()
    elif role == "super_admin":
        response = client.post(
            "/auth/bootstrap-admin",
            headers={"X-GoVan-Bootstrap-Token": TEST_ADMIN_BOOTSTRAP_TOKEN},
            json={"name": name, "email": email, "password": password},
        )
        assert response.status_code == 201
    else:
        # Endpoint tests seed legitimate principals directly. Public onboarding
        # is exercised through its approval workflow in test_auth.py.
        db = TestingSessionLocal()
        try:
            db.add(models.User(
                name=name,
                email=email,
                hashed_password=hash_password(password),
                role=models.UserRole(role),
            ))
            db.commit()
        finally:
            db.close()

    resp = client.post("/auth/login", data={"username": email, "password": password})
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def mark_legacy_booking_confirmed(booking_id, trip_id):
    """Seed an already-confirmed historical booking for trip audience tests."""
    from datetime import date
    db = TestingSessionLocal()
    try:
        booking = db.get(models.Booking, booking_id)
        booking.status = "confirmed"
        booking.trip_id = trip_id
        booking.service_date = date.today()
        trip = db.get(models.Trip, trip_id)
        trip.service_date = date.today()
        db.commit()
    finally:
        db.close()
