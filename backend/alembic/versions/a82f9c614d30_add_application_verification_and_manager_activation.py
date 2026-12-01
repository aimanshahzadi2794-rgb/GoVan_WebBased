"""add applicant verification and fleet manager activation tokens

Revision ID: a82f9c614d30
Revises: 3c91d7e42a6b
Create Date: 2026-12-01
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a82f9c614d30"
down_revision: Union[str, None] = "3c91d7e42a6b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "organization_applications" not in inspector.get_table_names():
        raise RuntimeError("organization_applications is missing; apply revision 3c91d7e42a6b first")
    if "organization_application_workflows" not in inspector.get_table_names():
        op.create_table(
            "organization_application_workflows",
            sa.Column("application_id", sa.Integer(), nullable=False),
            sa.Column("email_verified_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("fleet_manager_id", sa.Integer(), nullable=True),
            sa.Column("provisioned_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("provisioned_by_id", sa.Integer(), nullable=True),
            sa.ForeignKeyConstraint(["application_id"], ["organization_applications.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["fleet_manager_id"], ["users.id"], ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["provisioned_by_id"], ["users.id"], ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("application_id"),
        )
        op.create_index(
            "ix_organization_application_workflows_fleet_manager_id",
            "organization_application_workflows",
            ["fleet_manager_id"],
            unique=True,
        )
        op.create_index(
            "ix_organization_application_workflows_provisioned_by_id",
            "organization_application_workflows",
            ["provisioned_by_id"],
            unique=False,
        )

    if "organization_application_tokens" not in sa.inspect(bind).get_table_names():
        op.create_table(
            "organization_application_tokens",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("application_id", sa.Integer(), nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=True),
            sa.Column("purpose", sa.String(length=32), nullable=False),
            sa.Column("token_hash", sa.String(length=64), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.CheckConstraint(
                "purpose IN ('email_verification', 'applicant_status', 'fleet_manager_activation')",
                name="ck_organization_application_tokens_organization_application_token_purpose",
            ),
            sa.CheckConstraint(
                "(purpose = 'fleet_manager_activation' AND user_id IS NOT NULL) OR "
                "(purpose != 'fleet_manager_activation' AND user_id IS NULL)",
                name="ck_organization_application_tokens_organization_application_token_target",
            ),
            sa.ForeignKeyConstraint(["application_id"], ["organization_applications.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_organization_application_tokens_id", "organization_application_tokens", ["id"], unique=False)
        op.create_index("ix_organization_application_tokens_application_id", "organization_application_tokens", ["application_id"], unique=False)
        op.create_index("ix_organization_application_tokens_user_id", "organization_application_tokens", ["user_id"], unique=False)
        op.create_index("ix_organization_application_tokens_token_hash", "organization_application_tokens", ["token_hash"], unique=True)
        op.create_index(
            "ix_org_application_tokens_app_purpose",
            "organization_application_tokens",
            ["application_id", "purpose"],
            unique=False,
        )


def downgrade() -> None:
    op.drop_index("ix_org_application_tokens_app_purpose", table_name="organization_application_tokens")
    op.drop_index("ix_organization_application_tokens_token_hash", table_name="organization_application_tokens")
    op.drop_index("ix_organization_application_tokens_user_id", table_name="organization_application_tokens")
    op.drop_index("ix_organization_application_tokens_application_id", table_name="organization_application_tokens")
    op.drop_index("ix_organization_application_tokens_id", table_name="organization_application_tokens")
    op.drop_table("organization_application_tokens")
    op.drop_index(
        "ix_organization_application_workflows_provisioned_by_id",
        table_name="organization_application_workflows",
    )
    op.drop_index(
        "ix_organization_application_workflows_fleet_manager_id",
        table_name="organization_application_workflows",
    )
    op.drop_table("organization_application_workflows")
