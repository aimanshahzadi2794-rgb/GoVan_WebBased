"""add organization scoped member signup requests

Revision ID: f3a7c9d2e610
Revises: a82f9c614d30
"""
from alembic import op
import sqlalchemy as sa

revision = "f3a7c9d2e610"
down_revision = "a82f9c614d30"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "organization_member_requests",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("password_hash", sa.String(), nullable=True),
        sa.Column("role", sa.String(length=24), nullable=False),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="pending", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reviewed_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.CheckConstraint("role IN ('driver', 'passenger', 'guardian')", name="org_member_request_role"),
        sa.CheckConstraint("status IN ('pending', 'approved', 'rejected')", name="org_member_request_status"),
    )
    op.create_index("ix_organization_member_requests_id", "organization_member_requests", ["id"])
    op.create_index("ix_organization_member_requests_organization_id", "organization_member_requests", ["organization_id"])
    op.create_index("ix_org_member_requests_organization_status", "organization_member_requests", ["organization_id", "status"])
    op.create_index(
        "uq_pending_org_member_request_email",
        "organization_member_requests",
        [sa.text("lower(email)")], unique=True,
        sqlite_where=sa.text("status = 'pending'"),
        postgresql_where=sa.text("status = 'pending'"),
    )


def downgrade():
    op.drop_index("uq_pending_org_member_request_email", table_name="organization_member_requests")
    op.drop_index("ix_org_member_requests_organization_status", table_name="organization_member_requests")
    op.drop_index("ix_organization_member_requests_organization_id", table_name="organization_member_requests")
    op.drop_index("ix_organization_member_requests_id", table_name="organization_member_requests")
    op.drop_table("organization_member_requests")
