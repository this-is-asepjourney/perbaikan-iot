"""Initial schema for IoT Device Repair Management System

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-31 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "factories",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
        sa.UniqueConstraint("code"),
    )
    op.create_index("ix_factories_name", "factories", ["name"], unique=True)
    op.create_index("ix_factories_code", "factories", ["code"], unique=True)

    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("username", sa.String(length=100), nullable=False),
        sa.Column("full_name", sa.String(length=150), nullable=True),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("username"),
    )
    op.create_index("ix_users_username", "users", ["username"], unique=True)

    op.create_table(
        "system_settings",
        sa.Column("key", sa.String(length=100), nullable=False),
        sa.Column("value", sa.String(length=255), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("key"),
    )

    op.create_table(
        "lines",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("factory_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["factory_id"], ["factories.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("factory_id", "code", name="uq_lines_factory_code"),
        sa.UniqueConstraint("factory_id", "name", name="uq_lines_factory_name"),
    )
    op.create_index("ix_lines_factory_id", "lines", ["factory_id"], unique=False)

    op.create_table(
        "devices",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("mcid", sa.String(length=100), nullable=True),
        sa.Column("mac_address", sa.String(length=32), nullable=True),
        sa.Column("factory_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("line_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["factory_id"], ["factories.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["line_id"], ["lines.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("mcid"),
        sa.UniqueConstraint("mac_address"),
    )
    op.create_index("ix_devices_mcid", "devices", ["mcid"], unique=True)
    op.create_index("ix_devices_mac_address", "devices", ["mac_address"], unique=True)
    op.create_index("ix_devices_factory_id", "devices", ["factory_id"], unique=False)
    op.create_index("ix_devices_line_id", "devices", ["line_id"], unique=False)
    op.create_index("ix_devices_status", "devices", ["status"], unique=False)

    op.create_table(
        "repairs",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("repair_code", sa.String(length=32), nullable=False),
        sa.Column("device_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("technician_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("factory_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("line_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("repair_date", sa.Date(), nullable=False),
        sa.Column("problem_category", sa.String(length=64), nullable=False),
        sa.Column("problem", sa.Text(), nullable=False),
        sa.Column("repair_action", sa.Text(), nullable=False),
        sa.Column("component_replaced", sa.String(length=255), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("is_cancelled", sa.Boolean(), nullable=False),
        sa.Column("cancelled_reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["device_id"], ["devices.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["factory_id"], ["factories.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["line_id"], ["lines.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["technician_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("repair_code"),
    )
    op.create_index("ix_repairs_repair_code", "repairs", ["repair_code"], unique=True)
    op.create_index("ix_repairs_device_id", "repairs", ["device_id"], unique=False)
    op.create_index("ix_repairs_technician_id", "repairs", ["technician_id"], unique=False)
    op.create_index("ix_repairs_factory_id", "repairs", ["factory_id"], unique=False)
    op.create_index("ix_repairs_line_id", "repairs", ["line_id"], unique=False)
    op.create_index("ix_repairs_repair_date", "repairs", ["repair_date"], unique=False)
    op.create_index("ix_repairs_problem_category", "repairs", ["problem_category"], unique=False)
    op.create_index("ix_repairs_status", "repairs", ["status"], unique=False)
    op.create_index("ix_repairs_is_cancelled", "repairs", ["is_cancelled"], unique=False)

    op.create_table(
        "repair_photos",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("repair_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("photo_type", sa.String(length=20), nullable=False),
        sa.Column("file_path", sa.String(length=500), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("content_type", sa.String(length=100), nullable=False),
        sa.Column("file_size", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["repair_id"], ["repairs.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_repair_photos_repair_id", "repair_photos", ["repair_id"], unique=False)

    op.create_table(
        "activity_logs",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("action", sa.String(length=100), nullable=False),
        sa.Column("entity_type", sa.String(length=50), nullable=True),
        sa.Column("entity_id", sa.String(length=64), nullable=True),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_activity_logs_user_id", "activity_logs", ["user_id"], unique=False)
    op.create_index("ix_activity_logs_action", "activity_logs", ["action"], unique=False)
    op.create_index("ix_activity_logs_created_at", "activity_logs", ["created_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_activity_logs_created_at", table_name="activity_logs")
    op.drop_index("ix_activity_logs_action", table_name="activity_logs")
    op.drop_index("ix_activity_logs_user_id", table_name="activity_logs")
    op.drop_table("activity_logs")

    op.drop_index("ix_repair_photos_repair_id", table_name="repair_photos")
    op.drop_table("repair_photos")

    op.drop_index("ix_repairs_is_cancelled", table_name="repairs")
    op.drop_index("ix_repairs_status", table_name="repairs")
    op.drop_index("ix_repairs_problem_category", table_name="repairs")
    op.drop_index("ix_repairs_repair_date", table_name="repairs")
    op.drop_index("ix_repairs_line_id", table_name="repairs")
    op.drop_index("ix_repairs_factory_id", table_name="repairs")
    op.drop_index("ix_repairs_technician_id", table_name="repairs")
    op.drop_index("ix_repairs_device_id", table_name="repairs")
    op.drop_index("ix_repairs_repair_code", table_name="repairs")
    op.drop_table("repairs")

    op.drop_index("ix_devices_status", table_name="devices")
    op.drop_index("ix_devices_line_id", table_name="devices")
    op.drop_index("ix_devices_factory_id", table_name="devices")
    op.drop_index("ix_devices_mac_address", table_name="devices")
    op.drop_index("ix_devices_mcid", table_name="devices")
    op.drop_table("devices")

    op.drop_index("ix_lines_factory_id", table_name="lines")
    op.drop_table("lines")

    op.drop_table("system_settings")

    op.drop_index("ix_users_username", table_name="users")
    op.drop_table("users")

    op.drop_index("ix_factories_code", table_name="factories")
    op.drop_index("ix_factories_name", table_name="factories")
    op.drop_table("factories")
