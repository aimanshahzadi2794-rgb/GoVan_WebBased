"""Database engine and session configuration for SQLite and PostgreSQL."""
import os
from pathlib import Path

from sqlalchemy import MetaData, create_engine, event, text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.orm import declarative_base, sessionmaker


BACKEND_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BACKEND_DIR / "govan.db"

CONSTRAINT_NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_name)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


def resolve_database_url(value: str | None = None) -> URL:
    """Resolve the configured URL and select the explicitly supported PG driver."""
    raw_url = value or os.getenv("DATABASE_URL")
    if not raw_url:
        raw_url = f"sqlite:///{DEFAULT_DB_PATH.as_posix()}"

    url = make_url(raw_url)
    if url.drivername in {"postgres", "postgresql"}:
        # psycopg 3 is the supported PostgreSQL driver (see requirements.txt).
        url = url.set(drivername="postgresql+psycopg")
    elif url.drivername == "postgresql+psycopg2":
        raise ValueError(
            "PostgreSQL URLs must use postgresql:// or postgresql+psycopg://; "
            "psycopg2 is not installed."
        )
    elif not url.drivername.startswith("sqlite") and not url.drivername.startswith("postgresql+"):
        raise ValueError(f"Unsupported DATABASE_URL driver: {url.drivername}")

    if url.get_backend_name() == "postgresql" and url.host not in {
        "localhost", "127.0.0.1", "::1"
    }:
        # Database credentials and personal data must never cross an unencrypted
        # remote connection. `require` encrypts traffic; verify-ca/full also
        # validate the server certificate when a CA bundle is configured.
        sslmode = str(url.query.get("sslmode", "")).lower()
        if sslmode not in {"require", "verify-ca", "verify-full"}:
            raise ValueError(
                "Remote PostgreSQL DATABASE_URL requires sslmode=require, "
                "sslmode=verify-ca, or sslmode=verify-full."
            )
    return url


def create_database_engine(database_url: str | URL | None = None):
    """Create an engine with dialect-specific options and SQLite FK enforcement."""
    url = resolve_database_url(database_url) if isinstance(database_url, str) else database_url
    url = url or resolve_database_url()

    if url.get_backend_name() == "sqlite":
        engine = create_engine(
            url,
            connect_args={"check_same_thread": False, "timeout": 30},
        )

        @event.listens_for(engine, "connect")
        def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        return engine

    if url.get_backend_name() == "postgresql":
        return create_engine(
            url,
            pool_pre_ping=True,
            pool_size=int(os.getenv("DB_POOL_SIZE", "5")),
            max_overflow=int(os.getenv("DB_MAX_OVERFLOW", "10")),
            pool_timeout=int(os.getenv("DB_POOL_TIMEOUT", "30")),
            pool_recycle=int(os.getenv("DB_POOL_RECYCLE", "1800")),
        )

    raise ValueError(f"Unsupported database backend: {url.get_backend_name()}")


DATABASE_URL = resolve_database_url()
engine = create_database_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base(metadata=MetaData(naming_convention=CONSTRAINT_NAMING_CONVENTION))


def ensure_sqlite_schema():
    """Apply legacy SQLite-only column patches to an explicitly selected dev DB.

    Alembic is the schema source of truth for new databases. Keep this helper
    only for development compatibility with existing local SQLite files.
    """
    if engine.dialect.name != "sqlite":
        return

    with engine.begin() as conn:
        organization_columns = {
            row[1] for row in conn.exec_driver_sql("PRAGMA table_info(organizations)").fetchall()
        }
        if "is_active" not in organization_columns:
            conn.exec_driver_sql(
                "ALTER TABLE organizations ADD COLUMN is_active BOOLEAN NOT NULL DEFAULT 1"
            )

        user_columns = {
            row[1] for row in conn.exec_driver_sql("PRAGMA table_info(users)").fetchall()
        }
        if "is_active" not in user_columns:
            conn.exec_driver_sql("ALTER TABLE users ADD COLUMN is_active BOOLEAN NOT NULL DEFAULT 1")
        user_additions = {
            "license_number": "license_number VARCHAR",
            "phone": "phone VARCHAR",
            "license_expiry": "license_expiry DATE",
            "organization_id": "organization_id INTEGER REFERENCES organizations(id) ON DELETE SET NULL",
        }
        for column_name, ddl in user_additions.items():
            if column_name not in user_columns:
                conn.exec_driver_sql(f"ALTER TABLE users ADD COLUMN {ddl}")
        conn.exec_driver_sql(
            "CREATE INDEX IF NOT EXISTS ix_users_organization_id ON users(organization_id)"
        )

        vehicle_columns = {
            row[1] for row in conn.exec_driver_sql("PRAGMA table_info(vehicles)").fetchall()
        }
        additions = {
            "vehicle_type": "vehicle_type VARCHAR NOT NULL DEFAULT 'van'",
            "fuel_type": "fuel_type VARCHAR NOT NULL DEFAULT 'petrol'",
            "ownership_type": "ownership_type VARCHAR NOT NULL DEFAULT 'internal'",
            "odometer_km": "odometer_km INTEGER NOT NULL DEFAULT 0",
            "insurance_expiry": "insurance_expiry DATE",
            "fitness_expiry": "fitness_expiry DATE",
            "permit_expiry": "permit_expiry DATE",
            "next_service_due": "next_service_due DATE",
            "organization_id": "organization_id INTEGER REFERENCES organizations(id) ON DELETE SET NULL",
        }
        for column_name, ddl in additions.items():
            if column_name not in vehicle_columns:
                conn.exec_driver_sql(f"ALTER TABLE vehicles ADD COLUMN {ddl}")
        conn.exec_driver_sql(
            "CREATE INDEX IF NOT EXISTS ix_vehicles_organization_id ON vehicles(organization_id)"
        )

        route_columns = {
            row[1] for row in conn.exec_driver_sql("PRAGMA table_info(routes)").fetchall()
        }
        route_additions = {
            "days_of_week": "days_of_week JSON NOT NULL DEFAULT '[]'",
            "valid_from": "valid_from DATE",
            "valid_to": "valid_to DATE",
            "organization_id": "organization_id INTEGER REFERENCES organizations(id) ON DELETE SET NULL",
        }
        for column_name, ddl in route_additions.items():
            if column_name not in route_columns:
                conn.exec_driver_sql(f"ALTER TABLE routes ADD COLUMN {ddl}")
        conn.exec_driver_sql(
            "CREATE INDEX IF NOT EXISTS ix_routes_organization_id ON routes(organization_id)"
        )

        trip_columns = {
            row[1] for row in conn.exec_driver_sql("PRAGMA table_info(trips)").fetchall()
        }
        if "created_at" not in trip_columns:
            conn.exec_driver_sql("ALTER TABLE trips ADD COLUMN created_at DATETIME")

        booking_columns = {
            row[1] for row in conn.exec_driver_sql("PRAGMA table_info(bookings)").fetchall()
        }
        if "boarding_stop_id" not in booking_columns:
            conn.exec_driver_sql(
                "ALTER TABLE bookings ADD COLUMN boarding_stop_id INTEGER REFERENCES stops(id) ON DELETE SET NULL"
            )
        if "dropoff_stop_id" not in booking_columns:
            conn.exec_driver_sql(
                "ALTER TABLE bookings ADD COLUMN dropoff_stop_id INTEGER REFERENCES stops(id) ON DELETE SET NULL"
            )


def get_db():
    """FastAPI dependency that yields a database session and always closes it."""
    db = SessionLocal()
    try:
        if engine.dialect.name == "postgresql":
            # Transaction-scoped setting: safe with transaction poolers and set
            # before auth dependencies issue their first SELECT on this session.
            db.execute(text("SET TRANSACTION ISOLATION LEVEL READ COMMITTED"))
        yield db
    finally:
        db.close()
