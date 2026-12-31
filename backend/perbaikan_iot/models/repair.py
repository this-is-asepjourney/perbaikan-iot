from datetime import date, datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from perbaikan_iot.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Repair(Base):
    __tablename__ = "repairs"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    repair_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    device_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("devices.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    technician_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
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
    repair_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    problem_category: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    problem: Mapped[str] = mapped_column(Text, nullable=False)
    repair_action: Mapped[str] = mapped_column(Text, nullable=False, default="")
    component_replaced: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    is_cancelled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    cancelled_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        onupdate=utcnow,
        nullable=False,
    )

    device: Mapped["Device"] = relationship("Device", back_populates="repairs")
    technician: Mapped["User"] = relationship("User", back_populates="repairs")
    factory: Mapped["Factory"] = relationship("Factory")
    line: Mapped["Line"] = relationship("Line")
    photos: Mapped[list["RepairPhoto"]] = relationship(
        "RepairPhoto",
        back_populates="repair",
        order_by="asc(RepairPhoto.created_at)",
    )


class RepairPhoto(Base):
    __tablename__ = "repair_photos"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    repair_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("repairs.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    photo_type: Mapped[str] = mapped_column(String(20), nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    storage_backend: Mapped[str] = mapped_column(
        String(32), default="local", server_default="local", nullable=False
    )
    minio_bucket: Mapped[str | None] = mapped_column(String(100), nullable=True)
    object_key: Mapped[str | None] = mapped_column(String(500), nullable=True)
    external_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    repair: Mapped["Repair"] = relationship("Repair", back_populates="photos")
