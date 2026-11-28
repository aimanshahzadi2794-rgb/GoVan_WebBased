"""Alembic environment for the GoVan SQLAlchemy metadata."""
from logging.config import fileConfig

from alembic import context
from sqlalchemy import inspect

from app import models  # noqa: F401 - import models so all tables register on Base
from app.database import Base, DATABASE_URL, engine


config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# The environment variable is resolved by app.database; the ini URL is only a
# harmless local fallback and never contains credentials.
config.set_main_option("sqlalchemy.url", str(DATABASE_URL).replace("%", "%%"))
target_metadata = Base.metadata
_migration_connection = None


def include_object(obj, name, type_, reflected, compare_to):
    """Treat SQLite's anonymous UNIQUE autoindex as the named ORM constraint.

    The initial migration creates a table-level UNIQUE constraint. SQLite stores
    that as sqlite_autoindex_vehicles_*, while SQLAlchemy metadata names the same
    rule. Suppress only this equivalent constraint when it is physically present.
    """
    if (
        type_ == "unique_constraint"
        and not reflected
        and compare_to is None
        and getattr(obj, "name", None) == "uq_vehicles_plate_number"
        and getattr(getattr(obj, "table", None), "name", None) == "vehicles"
        and _migration_connection is not None
    ):
        inspector = inspect(_migration_connection)
        unique_columns = {
            tuple(item.get("column_names") or ())
            for item in inspector.get_unique_constraints("vehicles")
        }
        unique_columns.update(
            tuple(item.get("column_names") or ())
            for item in inspector.get_indexes("vehicles")
            if item.get("unique")
        )
        if ("plate_number",) in unique_columns:
            return False
    return True


def run_migrations_offline() -> None:
    context.configure(
        url=str(DATABASE_URL),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        render_as_batch=DATABASE_URL.get_backend_name() == "sqlite",
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    global _migration_connection
    with engine.connect() as connection:
        _migration_connection = connection
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            render_as_batch=connection.dialect.name == "sqlite",
            include_object=include_object,
        )
        with context.begin_transaction():
            context.run_migrations()
        _migration_connection = None


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
