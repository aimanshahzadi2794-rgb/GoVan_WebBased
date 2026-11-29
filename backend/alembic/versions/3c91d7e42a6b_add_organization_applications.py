"""add public organization applications and review lifecycle

Revision ID: 3c91d7e42a6b
Revises: e28fd54a9b17
Create Date: 2026-11-30
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "3c91d7e42a6b"
down_revision: Union[str, None] = "e28fd54a9b17"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "organization_applications" in inspector.get_table_names():
        raise RuntimeError(
            "organization_applications already exists; inspect its schema before applying this migration"
        )

    op.create_table(
        "organization_applications",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("reference", sa.String(length=36), nullable=False),
        sa.Column("organization_name", sa.String(length=200), nullable=False),
        sa.Column(
            "organization_type",
            postgresql.ENUM(
                "school", "university", "company", "fleet_owner",
                name="organizationtype", create_type=False,
            ),
            nullable=False,
        ),
        sa.Column("contact_person_name", sa.String(length=160), nullable=False),
        sa.Column("contact_email", sa.String(length=320), nullable=False),
        sa.Column("contact_phone", sa.String(length=32), nullable=False),
        sa.Column("city", sa.String(length=120), nullable=False),
        sa.Column("address", sa.String(length=500), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="pending", nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reviewed_by_id", sa.Integer(), nullable=True),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.Column("organization_id", sa.Integer(), nullable=True),
        sa.CheckConstraint("status IN ('pending', 'approved', 'rejected')", name="ck_organization_applications_organization_application_status"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["reviewed_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_organization_applications_id", "organization_applications", ["id"], unique=False)
    op.create_index("ix_organization_applications_reference", "organization_applications", ["reference"], unique=True)
    op.create_index("ix_organization_applications_reviewed_by_id", "organization_applications", ["reviewed_by_id"], unique=False)
    op.create_index("ix_organization_applications_organization_id", "organization_applications", ["organization_id"], unique=False)
    op.create_index(
        "ix_organization_applications_status_submitted_at",
        "organization_applications",
        ["status", "submitted_at"],
        unique=False,
    )
    op.create_index(
        "uq_pending_organization_application_identity",
        "organization_applications",
        [sa.text("lower(organization_name)"), sa.text("lower(contact_email)")],
        unique=True,
        sqlite_where=sa.text("status = 'pending'"),
        postgresql_where=sa.text("status = 'pending'"),
    )


def downgrade() -> None:
    op.drop_index("uq_pending_organization_application_identity", table_name="organization_applications")
    op.drop_index("ix_organization_applications_status_submitted_at", table_name="organization_applications")
    op.drop_index("ix_organization_applications_organization_id", table_name="organization_applications")
    op.drop_index("ix_organization_applications_reviewed_by_id", table_name="organization_applications")
    op.drop_index("ix_organization_applications_reference", table_name="organization_applications")
    op.drop_index("ix_organization_applications_id", table_name="organization_applications")
    op.drop_table("organization_applications")
