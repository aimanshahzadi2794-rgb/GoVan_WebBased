"""
GoVan MVP backend -- modular monolith entrypoint.

Each domain module lives in its own router (app/routers/*), matching the
module boundaries from the SRS and the architecture diagram. This file
only wires them together; it holds no business logic of its own.
"""
from contextlib import asynccontextmanager
import logging
import os

from alembic.config import Config
from alembic.script import ScriptDirectory
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text

from .database import BACKEND_DIR, Base, engine, ensure_sqlite_schema
from .routers import auth, vehicles, drivers, routes, trips, bookings, alerts, maintenance, users, organizations, reports, guardian, audit, organization_applications
from .routers import geocode, demo, schools, route_discovery
from .routers import notifications, driver_marketplace, transport_arrangements

logger = logging.getLogger(__name__)


def _enabled(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _assert_production_schema_current() -> None:
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    script = ScriptDirectory.from_config(config)
    expected_heads = set(script.get_heads())

    with engine.connect() as connection:
        if not inspect(connection).has_table("alembic_version"):
            raise RuntimeError(
                "Database schema is not managed by Alembic. Run `alembic upgrade head` "
                "as a controlled deployment step before starting GoVan in production."
            )
        applied = set(connection.execute(text("SELECT version_num FROM alembic_version")).scalars())

    if applied != expected_heads:
        raise RuntimeError(
            "Database schema revision is behind or diverged from the application. "
            f"Applied revisions: {sorted(applied)}; expected heads: {sorted(expected_heads)}. "
            "Run `alembic upgrade head` as a controlled deployment step."
        )


@asynccontextmanager
async def lifespan(_app: FastAPI):
    environment = os.getenv("GOVAN_ENV", "development").strip().lower()
    auto_create = _enabled("GOVAN_AUTO_CREATE_SCHEMA", default=False)

    if environment == "production":
        if auto_create:
            raise RuntimeError("GOVAN_AUTO_CREATE_SCHEMA cannot be enabled in production")
        _assert_production_schema_current()
    elif auto_create:
        # Development-only compatibility for fresh/local SQLite databases.
        # Never run this implicitly and never use it as a production migration.
        Base.metadata.create_all(bind=engine)
        ensure_sqlite_schema()
    else:
        logger.info(
            "Automatic schema creation is disabled; apply Alembic migrations before serving requests."
        )

    yield

app = FastAPI(
    title="GoVan MVP API",
    description="Modular-monolith backend for the GoVan fleet coordination MVP.",
    version="0.1.0",
    lifespan=lifespan,
)

_default_origins = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174,http://localhost:5175,http://127.0.0.1:5175,http://localhost:5180,http://127.0.0.1:5180,http://localhost:5500,http://127.0.0.1:5500"
allowed_origins = [
    origin.strip()
    for origin in os.getenv("GOVAN_CORS_ORIGINS", _default_origins).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(vehicles.router)
app.include_router(drivers.router)
app.include_router(routes.router)
app.include_router(route_discovery.router)
app.include_router(trips.router)
app.include_router(bookings.router)
app.include_router(alerts.router)
app.include_router(notifications.router)
app.include_router(driver_marketplace.router)
app.include_router(transport_arrangements.router)
app.include_router(maintenance.router)
app.include_router(geocode.router)
app.include_router(demo.router)
app.include_router(users.router)
app.include_router(organizations.router)
app.include_router(organization_applications.router)
app.include_router(reports.router)
app.include_router(guardian.router)
app.include_router(audit.router)
app.include_router(schools.router)

@app.get("/health", tags=["health"])
def health():
    return {"status": "ok"}
