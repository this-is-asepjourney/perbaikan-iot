from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from perbaikan_iot.models.device import Device
from perbaikan_iot.models.repair import Repair


class DeviceRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, device_id: UUID) -> Device | None:
        stmt = (
            select(Device)
            .options(joinedload(Device.factory), joinedload(Device.line))
            .where(Device.id == device_id)
        )
        return self.db.scalar(stmt)

    def get_by_mcid(self, mcid: str) -> Device | None:
        stmt = (
            select(Device)
            .options(joinedload(Device.factory), joinedload(Device.line))
            .where(Device.mcid == mcid)
        )
        return self.db.scalar(stmt)

    def get_by_mac(self, mac_address: str) -> Device | None:
        stmt = (
            select(Device)
            .options(joinedload(Device.factory), joinedload(Device.line))
            .where(Device.mac_address == mac_address)
        )
        return self.db.scalar(stmt)

    def list_devices(
        self,
        *,
        search: str | None = None,
        factory_id: UUID | None = None,
        line_id: UUID | None = None,
        status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Device]:
        stmt = select(Device).options(joinedload(Device.factory), joinedload(Device.line))
        if search:
            pattern = f"%{search.strip().upper()}%"
            stmt = stmt.where(
                or_(
                    func.upper(Device.mcid).like(pattern),
                    func.upper(Device.mac_address).like(pattern),
                )
            )
        if factory_id:
            stmt = stmt.where(Device.factory_id == factory_id)
        if line_id:
            stmt = stmt.where(Device.line_id == line_id)
        if status:
            stmt = stmt.where(Device.status == status)
        stmt = stmt.order_by(Device.updated_at.desc(), Device.created_at.desc()).limit(limit).offset(offset)
        return list(self.db.scalars(stmt).all())

    def get_repair_counts(self, device_ids: list[UUID]) -> dict[UUID, int]:
        if not device_ids:
            return {}
        stmt = (
            select(Repair.device_id, func.count(Repair.id))
            .where(Repair.device_id.in_(device_ids), Repair.is_cancelled.is_(False))
            .group_by(Repair.device_id)
        )
        return {row[0]: int(row[1]) for row in self.db.execute(stmt).all()}

    def count_all(self) -> int:
        return int(self.db.scalar(select(func.count(Device.id))) or 0)

    def create(
        self,
        *,
        mcid: str | None,
        mac_address: str | None,
        factory_id: UUID,
        line_id: UUID,
        status: str,
        notes: str | None,
    ) -> Device:
        device = Device(
            mcid=mcid,
            mac_address=mac_address,
            factory_id=factory_id,
            line_id=line_id,
            status=status,
            notes=notes,
        )
        self.db.add(device)
        self.db.flush()
        return device
