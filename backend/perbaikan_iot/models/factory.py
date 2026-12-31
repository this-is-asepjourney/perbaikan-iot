from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from perbaikan_iot.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Factory(Base):
    __tablename__ = "factories"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(150), unique=True, nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    lines: Mapped[list["Line"]] = relationship("Line", back_populates="factory", cascade="all, delete-orphan")
    devices: Mapped[list["Device"]] = relationship("Device", back_populates="factory")


class Line(Base):
    __tablename__ = "lines"
    __table_args__ = (
        UniqueConstraint("factory_id", "code", name="uq_lines_factory_code"),
        UniqueConstraint("factory_id", "name", name="uq_lines_factory_name"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    factory_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("factories.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    factory: Mapped["Factory"] = relationship("Factory", back_populates="lines")
    devices: Mapped[list["Device"]] = relationship("Device", back_populates="line")
