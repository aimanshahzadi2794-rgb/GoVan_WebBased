"""add booking lifecycle decision fields

Revision ID: c4e7b219a830
Revises: d7c2a91b4e60
"""
from alembic import op
import sqlalchemy as sa

revision = "c4e7b219a830"
down_revision = "d7c2a91b4e60"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("bookings") as batch_op:
        batch_op.add_column(sa.Column("approved_by_user_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("rejection_reason", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("completed_at", sa.DateTime(), nullable=True))
        batch_op.create_foreign_key(
            "fk_bookings_approved_by_user_id_users", "users", ["approved_by_user_id"], ["id"], ondelete="SET NULL"
        )


def downgrade():
    with op.batch_alter_table("bookings") as batch_op:
        batch_op.drop_constraint("fk_bookings_approved_by_user_id_users", type_="foreignkey")
        batch_op.drop_column("completed_at")
        batch_op.drop_column("rejection_reason")
        batch_op.drop_column("approved_by_user_id")
