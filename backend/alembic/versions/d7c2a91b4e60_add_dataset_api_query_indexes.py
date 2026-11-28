"""add dataset API query indexes

Revision ID: d7c2a91b4e60
Revises: b85a1479640d
Create Date: 2026-11-25
"""
from typing import Sequence, Union

from alembic import op


revision: str = "d7c2a91b4e60"
down_revision: Union[str, None] = "b85a1479640d"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Authorization, capacity and time-window list predicates use these keys.
    op.create_index(
        "ix_student_transport_profiles_operator_user",
        "student_transport_profiles",
        ["assigned_operator_id", "user_id"],
        unique=False,
    )
    op.create_index(
        "ix_trip_locations_trip_recorded_id",
        "trip_locations",
        ["trip_id", "recorded_at", "id"],
        unique=False,
    )
    op.create_index(
        "ix_bookings_passenger_status",
        "bookings",
        ["passenger_id", "status"],
        unique=False,
    )
    op.create_index(
        "ix_bookings_route_status",
        "bookings",
        ["route_id", "status"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_bookings_route_status", table_name="bookings")
    op.drop_index("ix_bookings_passenger_status", table_name="bookings")
    op.drop_index("ix_trip_locations_trip_recorded_id", table_name="trip_locations")
    op.drop_index("ix_student_transport_profiles_operator_user", table_name="student_transport_profiles")
