from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from perbaikan_iot.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Device(Base):
    __tablename__ = "devices"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    mcid: Mapped[str | None] = mapped_column(String(100), unique=True, nullable=True, index=True)
    mac_address: Mapped[str | None] = mapped_column(String(32), unique=True, nullable=True, index=True)
    factory_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("factories.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    line_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("lines.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False, index=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        onupdate=utcnow,
        nullable=False,
    )

    factory: Mapped["Factory"] = relationship("Factory", back_populates="devices")
    line: Mapped["Line"] = relationship("Line", back_populates="devices")
    repairs: Mapped[list["Repair"]] = relationship(
        "Repair",
        back_populates="device",
        order_by="desc(Repair.created_at)",
    )
