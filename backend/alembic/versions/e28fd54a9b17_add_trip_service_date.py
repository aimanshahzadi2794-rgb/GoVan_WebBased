"""add service date to concrete trip runs

Revision ID: e28fd54a9b17
Revises: c4e7b219a830
Create Date: 2026-11-27
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e28fd54a9b17"
down_revision: Union[str, None] = "c4e7b219a830"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("trips", sa.Column("service_date", sa.Date(), nullable=True))
    # A legacy trip can be inferred safely only when every dated booking
    # attached to it agrees. Ambiguous trips remain NULL for explicit
    # reconciliation; do not guess which service run their location belongs to.
    op.execute(sa.text(
        """
        UPDATE trips
        SET service_date = (
            SELECT MIN(bookings.service_date)
            FROM bookings
            WHERE bookings.trip_id = trips.id
              AND bookings.service_date IS NOT NULL
            HAVING COUNT(DISTINCT bookings.service_date) = 1
        )
        WHERE service_date IS NULL
        """
    ))
    op.create_index(
        "ix_trips_service_date_status",
        "trips",
        ["service_date", "status"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_trips_service_date_status", table_name="trips")
    op.drop_column("trips", "service_date")
