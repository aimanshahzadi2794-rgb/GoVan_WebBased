"""Add recurring transport arrangements."""
from alembic import op
import sqlalchemy as sa

revision = "b2a39c710de4"
down_revision = "c1b4e8a921d0"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "transport_arrangements",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("listing_id", sa.Integer(), sa.ForeignKey("provider_service_listings.id"), nullable=False, index=True),
        sa.Column("guardian_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False, index=True),
        sa.Column("passenger_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False, index=True),
        sa.Column("pickup", sa.String(160), nullable=False),
        sa.Column("destination", sa.String(160), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.CheckConstraint("status IN ('pending','accepted','rejected','cancelled')", name="arrangement_status"),
    )
    predicate = sa.text("status IN ('pending','accepted')")
    op.create_index("uq_open_arrangement_child", "transport_arrangements", ["passenger_id"],
                    unique=True, sqlite_where=predicate, postgresql_where=predicate)


def downgrade():
    op.drop_table("transport_arrangements")
