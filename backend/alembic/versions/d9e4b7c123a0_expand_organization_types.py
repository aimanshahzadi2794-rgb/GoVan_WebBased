"""Expand organization types for enrollment.

Revision ID: d9e4b7c123a0
Revises: b2a39c710de4
"""
from alembic import op
import sqlalchemy as sa

revision = "d9e4b7c123a0"
down_revision = "b2a39c710de4"
branch_labels = None
depends_on = None

NEW_TYPES = ("college", "office", "university_office", "other")


def upgrade():
    # SQLite stores these values as text without a length constraint.
    if op.get_context().dialect.name == "postgresql":
        with op.get_context().autocommit_block():
            for value in NEW_TYPES:
                op.execute(sa.text(f"ALTER TYPE organizationtype ADD VALUE IF NOT EXISTS '{value}'"))


def downgrade():
    bind = op.get_bind()
    for table, column in (("organizations", "type"), ("organization_applications", "organization_type")):
        count = bind.execute(
            sa.text(f"SELECT COUNT(*) FROM {table} WHERE CAST({column} AS TEXT) IN :values")
            .bindparams(sa.bindparam("values", expanding=True)),
            {"values": list(NEW_TYPES)},
        ).scalar()
        if count:
            raise RuntimeError("Convert new organization types before downgrading.")
    # PostgreSQL enum values are retained because removing them requires recreating the type.
