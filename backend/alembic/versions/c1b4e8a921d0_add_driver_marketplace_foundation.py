"""add driver verification, enterprise membership and service listings

Revision ID: c1b4e8a921d0
Revises: f3a7c9d2e610
"""
from alembic import op
import sqlalchemy as sa

revision = "c1b4e8a921d0"
down_revision = "f3a7c9d2e610"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("vehicles", sa.Column("owner_user_id", sa.Integer(), nullable=True))
    op.create_index("ix_vehicles_owner_user_id", "vehicles", ["owner_user_id"])
    op.create_table(
        "driver_verification_profiles",
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("status", sa.String(24), server_default="email_pending", nullable=False),
        sa.Column("email_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("service_area", sa.String(160), nullable=True),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reviewed_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("review_reason", sa.Text(), nullable=True),
        sa.Column("identity_checked", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("license_checked", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("vehicle_checked", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.CheckConstraint("status IN ('email_pending', 'profile_incomplete', 'pending_review', 'verified', 'rejected', 'suspended')", name="driver_profile_status"),
    )
    op.create_table(
        "driver_email_verification_tokens",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_driver_email_verification_tokens_user_id", "driver_email_verification_tokens", ["user_id"])
    op.create_index("ix_driver_email_verification_tokens_token_hash", "driver_email_verification_tokens", ["token_hash"], unique=True)
    op.create_table(
        "organization_driver_memberships",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("driver_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("invited_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("status", sa.String(16), server_default="invited", nullable=False),
        sa.Column("can_view_assigned_work", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("can_manage_vehicles", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("status IN ('invited', 'active', 'rejected', 'revoked')", name="org_driver_membership_status"),
        sa.UniqueConstraint("organization_id", "driver_user_id", name="uq_org_driver_membership"),
    )
    op.create_index("ix_organization_driver_memberships_organization_id", "organization_driver_memberships", ["organization_id"])
    op.create_index("ix_organization_driver_memberships_driver_user_id", "organization_driver_memberships", ["driver_user_id"])
    op.create_index("ix_org_driver_membership_org_status", "organization_driver_memberships", ["organization_id", "status"])
    op.create_table(
        "provider_service_listings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("owner_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=True),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=True),
        sa.Column("vehicle_id", sa.Integer(), sa.ForeignKey("vehicles.id", ondelete="SET NULL"), nullable=True),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("pickup_area", sa.String(160), nullable=False),
        sa.Column("destination_area", sa.String(160), nullable=False),
        sa.Column("distance_km", sa.Float(), nullable=False),
        sa.Column("available_seats", sa.Integer(), nullable=False),
        sa.Column("service_days", sa.String(64), nullable=False),
        sa.Column("departure_time", sa.String(5), nullable=False),
        sa.Column("return_time", sa.String(5), nullable=True),
        sa.Column("monthly_fare", sa.Float(), nullable=False),
        sa.Column("status", sa.String(16), server_default="draft", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("(owner_user_id IS NOT NULL AND organization_id IS NULL) OR (owner_user_id IS NULL AND organization_id IS NOT NULL)", name="service_listing_single_owner"),
        sa.CheckConstraint("status IN ('draft', 'active', 'inactive')", name="service_listing_status"),
        sa.CheckConstraint("available_seats > 0", name="service_listing_positive_seats"),
        sa.CheckConstraint("monthly_fare >= 0", name="service_listing_nonnegative_fare"),
    )
    op.create_index("ix_service_listings_org_status", "provider_service_listings", ["organization_id", "status"])
    op.create_index("ix_service_listings_user_status", "provider_service_listings", ["owner_user_id", "status"])


def downgrade():
    op.drop_index("ix_service_listings_user_status", table_name="provider_service_listings")
    op.drop_index("ix_service_listings_org_status", table_name="provider_service_listings")
    op.drop_table("provider_service_listings")
    op.drop_index("ix_org_driver_membership_org_status", table_name="organization_driver_memberships")
    op.drop_index("ix_organization_driver_memberships_driver_user_id", table_name="organization_driver_memberships")
    op.drop_index("ix_organization_driver_memberships_organization_id", table_name="organization_driver_memberships")
    op.drop_table("organization_driver_memberships")
    op.drop_index("ix_driver_email_verification_tokens_token_hash", table_name="driver_email_verification_tokens")
    op.drop_index("ix_driver_email_verification_tokens_user_id", table_name="driver_email_verification_tokens")
    op.drop_table("driver_email_verification_tokens")
    op.drop_table("driver_verification_profiles")
    op.drop_index("ix_vehicles_owner_user_id", table_name="vehicles")
    op.drop_column("vehicles", "owner_user_id")
