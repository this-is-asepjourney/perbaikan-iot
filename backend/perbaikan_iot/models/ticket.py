from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from perbaikan_iot.core.database import Base

BigIntPK = BigInteger().with_variant(Integer, "sqlite")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class RepairTicket(Base):
    """Homelab table: iot_repair_tickets (INTEGRASI_PERBAIKAN_IOT.md Section 3.2)."""

    __tablename__ = "iot_repair_tickets"
    __table_args__ = (
        Index("idx_repair_tickets_device_status", "device_serial", "status"),
        Index("idx_repair_tickets_opened_at", "opened_at"),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    ticket_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    device_serial: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    device_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("devices.id", ondelete="SET NULL"),
        nullable=True,
    )
    linked_repair_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("repairs.id", ondelete="SET NULL"),
        nullable=True,
    )
    source_group: Mapped[str] = mapped_column(String(32), nullable=False, default="eternal")
    source_rule: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    severity: Mapped[str] = mapped_column(String(16), nullable=False, default="medium")
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="open")
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    diagnosis: Mapped[str] = mapped_column(Text, nullable=False, default="")
    resolution: Mapped[str] = mapped_column(Text, nullable=False, default="")
    assigned_to: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    reported_by: Mapped[str] = mapped_column(String(80), nullable=False, default="aaron-brain")
    evidence_urls: Mapped[list[Any]] = mapped_column(JSON, nullable=False, default=list)
    meta_data: Mapped[dict[str, Any]] = mapped_column("metadata", JSON, nullable=False, default=dict)
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        onupdate=utcnow,
        nullable=False,
    )

    logs: Mapped[list["RepairTicketLog"]] = relationship(
        "RepairTicketLog",
        back_populates="ticket",
        cascade="all, delete-orphan",
        order_by="desc(RepairTicketLog.created_at), desc(RepairTicketLog.id)",
    )


class RepairTicketLog(Base):
    """Homelab table: iot_repair_logs (INTEGRASI_PERBAIKAN_IOT.md Section 3.2)."""

    __tablename__ = "iot_repair_logs"
    __table_args__ = (Index("idx_repair_logs_ticket_time", "ticket_id", "created_at"),)

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    ticket_id: Mapped[int] = mapped_column(
        BigIntPK,
        ForeignKey("iot_repair_tickets.id", ondelete="CASCADE"),
        nullable=False,
    )
    actor: Mapped[str] = mapped_column(String(80), nullable=False, default="system")
    action_type: Mapped[str] = mapped_column(String(32), nullable=False, default="note")
    old_status: Mapped[str] = mapped_column(String(24), nullable=False, default="")
    new_status: Mapped[str] = mapped_column(String(24), nullable=False, default="")
    message: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    ticket: Mapped["RepairTicket"] = relationship("RepairTicket", back_populates="logs")


class DeviceMaintenance(Base):
    """Homelab table: iot_device_maintenance (INTEGRASI_PERBAIKAN_IOT.md Section 3.2)."""

    __tablename__ = "iot_device_maintenance"
    __table_args__ = (Index("idx_maintenance_due", "status", "next_due_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    device_serial: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    task_name: Mapped[str] = mapped_column(String(140), nullable=False)
    interval_days: Mapped[int] = mapped_column(Integer, nullable=False, default=30)
    last_done_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    next_due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    assigned_to: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="scheduled")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        onupdate=utcnow,
        nullable=False,
    )
