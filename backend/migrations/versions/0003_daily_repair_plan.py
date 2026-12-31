"""Add daily repair plan table

Revision ID: 0003_daily_repair_plan
Revises: 0002_homelab_aaron_integration
Create Date: 2026-12-31 19:15:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0003_daily_repair_plan"
down_revision: Union[str, None] = "0002_homelab_aaron_integration"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

BigIntPK = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def upgrade() -> None:
    bind = op.get_bind()
    tables = set(sa.inspect(bind).get_table_names())

    if "iot_repair_plans" not in tables:
        op.create_table(
            "iot_repair_plans",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("plan_date", sa.Date(), nullable=False),
            sa.Column("device_serial", sa.String(length=100), nullable=False),
            sa.Column("device_id", sa.Uuid(as_uuid=True), nullable=True),
            sa.Column("ticket_id", BigIntPK, nullable=True),
            sa.Column("priority", sa.String(length=16), nullable=False, server_default="medium"),
            sa.Column("status", sa.String(length=24), nullable=False, server_default="planned"),
            sa.Column("assigned_to", sa.String(length=80), nullable=False, server_default=""),
            sa.Column("notes", sa.Text(), nullable=False, server_default=""),
            sa.Column("created_by", sa.String(length=80), nullable=False, server_default=""),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                server_default=sa.text("CURRENT_TIMESTAMP"),
                nullable=False,
            ),
            sa.Column(
                "updated_at",
                sa.DateTime(timezone=True),
                server_default=sa.text("CURRENT_TIMESTAMP"),
                nullable=False,
            ),
            sa.ForeignKeyConstraint(["device_id"], ["devices.id"], ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["ticket_id"], ["iot_repair_tickets.id"], ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("plan_date", "device_serial", name="uq_repair_plan_date_serial"),
        )
        op.create_index("ix_iot_repair_plans_plan_date", "iot_repair_plans", ["plan_date"])
        op.create_index("ix_iot_repair_plans_device_serial", "iot_repair_plans", ["device_serial"])
        op.create_index("idx_repair_plans_date_status", "iot_repair_plans", ["plan_date", "status"])


def downgrade() -> None:
    bind = op.get_bind()
    tables = set(sa.inspect(bind).get_table_names())
    if "iot_repair_plans" in tables:
        op.drop_table("iot_repair_plans")
