"""Add Homelab Aaron Core v3.5 integration tables and MinIO metadata columns

Revision ID: 0002_homelab_aaron_integration
Revises: 0001_initial_schema
Create Date: 2026-12-31 10:20:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_homelab_aaron_integration"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

BigIntPK = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def upgrade() -> None:
    with op.batch_alter_table("repair_photos") as batch_op:
        batch_op.add_column(
            sa.Column("storage_backend", sa.String(length=32), server_default="local", nullable=False)
        )
        batch_op.add_column(sa.Column("minio_bucket", sa.String(length=100), nullable=True))
        batch_op.add_column(sa.Column("object_key", sa.String(length=500), nullable=True))
        batch_op.add_column(sa.Column("external_url", sa.String(length=1000), nullable=True))

    op.create_table(
        "iot_repair_tickets",
        sa.Column("id", BigIntPK, autoincrement=True, nullable=False),
        sa.Column("ticket_code", sa.String(length=32), nullable=False),
        sa.Column("device_serial", sa.String(length=64), nullable=False),
        sa.Column("device_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("linked_repair_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("source_group", sa.String(length=32), nullable=False, server_default="eternal"),
        sa.Column("source_rule", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("severity", sa.String(length=16), nullable=False, server_default="medium"),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="open"),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("diagnosis", sa.Text(), nullable=False, server_default=""),
        sa.Column("resolution", sa.Text(), nullable=False, server_default=""),
        sa.Column("assigned_to", sa.String(length=80), nullable=False, server_default=""),
        sa.Column("reported_by", sa.String(length=80), nullable=False, server_default="aaron-brain"),
        sa.Column("evidence_urls", sa.JSON(), nullable=False),
        sa.Column("metadata", sa.JSON(), nullable=False),
        sa.Column("opened_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["device_id"], ["devices.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["linked_repair_id"], ["repairs.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("ticket_code"),
    )
    op.create_index("ix_iot_repair_tickets_device_serial", "iot_repair_tickets", ["device_serial"])
    op.create_index("idx_repair_tickets_device_status", "iot_repair_tickets", ["device_serial", "status"])
    op.create_index("idx_repair_tickets_opened_at", "iot_repair_tickets", ["opened_at"])

    op.create_table(
        "iot_repair_logs",
        sa.Column("id", BigIntPK, autoincrement=True, nullable=False),
        sa.Column("ticket_id", BigIntPK, nullable=False),
        sa.Column("actor", sa.String(length=80), nullable=False, server_default="system"),
        sa.Column("action_type", sa.String(length=32), nullable=False, server_default="note"),
        sa.Column("old_status", sa.String(length=24), nullable=False, server_default=""),
        sa.Column("new_status", sa.String(length=24), nullable=False, server_default=""),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["ticket_id"], ["iot_repair_tickets.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_repair_logs_ticket_time", "iot_repair_logs", ["ticket_id", "created_at"])

    op.create_table(
        "iot_device_maintenance",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("device_serial", sa.String(length=64), nullable=False),
        sa.Column("task_name", sa.String(length=140), nullable=False),
        sa.Column("interval_days", sa.Integer(), nullable=False, server_default="30"),
        sa.Column("last_done_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("next_due_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("assigned_to", sa.String(length=80), nullable=False, server_default=""),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="scheduled"),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_iot_device_maintenance_device_serial", "iot_device_maintenance", ["device_serial"])
    op.create_index("idx_maintenance_due", "iot_device_maintenance", ["status", "next_due_at"])


def downgrade() -> None:
    op.drop_index("idx_maintenance_due", table_name="iot_device_maintenance")
    op.drop_index("ix_iot_device_maintenance_device_serial", table_name="iot_device_maintenance")
    op.drop_table("iot_device_maintenance")

    op.drop_index("idx_repair_logs_ticket_time", table_name="iot_repair_logs")
    op.drop_table("iot_repair_logs")

    op.drop_index("idx_repair_tickets_opened_at", table_name="iot_repair_tickets")
    op.drop_index("idx_repair_tickets_device_status", table_name="iot_repair_tickets")
    op.drop_index("ix_iot_repair_tickets_device_serial", table_name="iot_repair_tickets")
    op.drop_table("iot_repair_tickets")

    with op.batch_alter_table("repair_photos") as batch_op:
        batch_op.drop_column("external_url")
        batch_op.drop_column("object_key")
        batch_op.drop_column("minio_bucket")
        batch_op.drop_column("storage_backend")
