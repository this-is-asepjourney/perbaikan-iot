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


def _table_names(bind: sa.Connection) -> set[str]:
    return set(sa.inspect(bind).get_table_names())


def _column_names(bind: sa.Connection, table_name: str) -> set[str]:
    return {col["name"] for col in sa.inspect(bind).get_columns(table_name)}


def _index_names(bind: sa.Connection, table_name: str) -> set[str]:
    return {idx["name"] for idx in sa.inspect(bind).get_indexes(table_name)}


def _create_index_if_missing(
    bind: sa.Connection,
    index_name: str,
    table_name: str,
    columns: list[str],
) -> None:
    if index_name not in _index_names(bind, table_name):
        op.create_index(index_name, table_name, columns)


def upgrade() -> None:
    bind = op.get_bind()
    tables = _table_names(bind)

    if "repair_photos" in tables:
        rp_cols = _column_names(bind, "repair_photos")
        missing_rp: list[sa.Column] = []
        if "storage_backend" not in rp_cols:
            missing_rp.append(
                sa.Column("storage_backend", sa.String(length=32), server_default="local", nullable=False)
            )
        if "minio_bucket" not in rp_cols:
            missing_rp.append(sa.Column("minio_bucket", sa.String(length=100), nullable=True))
        if "object_key" not in rp_cols:
            missing_rp.append(sa.Column("object_key", sa.String(length=500), nullable=True))
        if "external_url" not in rp_cols:
            missing_rp.append(sa.Column("external_url", sa.String(length=1000), nullable=True))
        if missing_rp:
            with op.batch_alter_table("repair_photos") as batch_op:
                for col in missing_rp:
                    batch_op.add_column(col)

    if "iot_repair_tickets" not in tables:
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
    else:
        # Handle tables pre-created via scripts/init_perbaikan_iot.sql
        rt_cols = _column_names(bind, "iot_repair_tickets")
        missing_rt: list[tuple[str, sa.Column, str]] = []
        if "device_id" not in rt_cols:
            missing_rt.append(
                ("fk_iot_repair_tickets_device_id", sa.Column("device_id", sa.Uuid(as_uuid=True), nullable=True), "devices")
            )
        if "linked_repair_id" not in rt_cols:
            missing_rt.append(
                ("fk_iot_repair_tickets_linked_repair_id", sa.Column("linked_repair_id", sa.Uuid(as_uuid=True), nullable=True), "repairs")
            )
        if missing_rt:
            with op.batch_alter_table("iot_repair_tickets") as batch_op:
                for fk_name, col, ref_table in missing_rt:
                    batch_op.add_column(col)
                    if ref_table in tables:
                        batch_op.create_foreign_key(
                            fk_name, ref_table, [col.name], ["id"], ondelete="SET NULL"
                        )

    _create_index_if_missing(bind, "ix_iot_repair_tickets_device_serial", "iot_repair_tickets", ["device_serial"])
    _create_index_if_missing(bind, "idx_repair_tickets_device_status", "iot_repair_tickets", ["device_serial", "status"])
    _create_index_if_missing(bind, "idx_repair_tickets_opened_at", "iot_repair_tickets", ["opened_at"])

    if "iot_repair_logs" not in tables:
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
    _create_index_if_missing(bind, "idx_repair_logs_ticket_time", "iot_repair_logs", ["ticket_id", "created_at"])

    if "iot_device_maintenance" not in tables:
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
    _create_index_if_missing(bind, "ix_iot_device_maintenance_device_serial", "iot_device_maintenance", ["device_serial"])
    _create_index_if_missing(bind, "idx_maintenance_due", "iot_device_maintenance", ["status", "next_due_at"])


def downgrade() -> None:
    bind = op.get_bind()
    tables = _table_names(bind)

    if "iot_device_maintenance" in tables:
        for idx in ("idx_maintenance_due", "ix_iot_device_maintenance_device_serial"):
            if idx in _index_names(bind, "iot_device_maintenance"):
                op.drop_index(idx, table_name="iot_device_maintenance")
        op.drop_table("iot_device_maintenance")

    if "iot_repair_logs" in tables:
        if "idx_repair_logs_ticket_time" in _index_names(bind, "iot_repair_logs"):
            op.drop_index("idx_repair_logs_ticket_time", table_name="iot_repair_logs")
        op.drop_table("iot_repair_logs")

    if "iot_repair_tickets" in tables:
        for idx in (
            "idx_repair_tickets_opened_at",
            "idx_repair_tickets_device_status",
            "ix_iot_repair_tickets_device_serial",
        ):
            if idx in _index_names(bind, "iot_repair_tickets"):
                op.drop_index(idx, table_name="iot_repair_tickets")
        op.drop_table("iot_repair_tickets")

    if "repair_photos" in tables:
        rp_cols = _column_names(bind, "repair_photos")
        existing_rp = [c for c in ("external_url", "object_key", "minio_bucket", "storage_backend") if c in rp_cols]
        if existing_rp:
            with op.batch_alter_table("repair_photos") as batch_op:
                for c in existing_rp:
                    batch_op.drop_column(c)
