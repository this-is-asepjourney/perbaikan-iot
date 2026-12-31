from datetime import date
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from perbaikan_iot.models.device import Device
from perbaikan_iot.models.repair import Repair, RepairPhoto


class RepairRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def _base_query(self):
        return select(Repair).options(
            joinedload(Repair.device),
            joinedload(Repair.factory),
            joinedload(Repair.line),
            joinedload(Repair.technician),
            selectinload(Repair.photos),
        )

    def get_by_id(self, repair_id: UUID) -> Repair | None:
        stmt = self._base_query().where(Repair.id == repair_id)
        return self.db.scalar(stmt)

    def get_by_code(self, repair_code: str) -> Repair | None:
        return self.db.scalar(select(Repair).where(Repair.repair_code == repair_code))

    def list_by_device(self, device_id: UUID, include_cancelled: bool = False) -> list[Repair]:
        stmt = self._base_query().where(Repair.device_id == device_id)
        if not include_cancelled:
            stmt = stmt.where(Repair.is_cancelled.is_(False))
        stmt = stmt.order_by(Repair.repair_date.desc(), Repair.created_at.desc())
        return list(self.db.scalars(stmt).unique().all())

    def list_filtered(
        self,
        *,
        start_date: date | None = None,
        end_date: date | None = None,
        factory_id: UUID | None = None,
        line_id: UUID | None = None,
        status: str | None = None,
        problem_category: str | None = None,
        mcid: str | None = None,
        mac_address: str | None = None,
        search: str | None = None,
        include_cancelled: bool = False,
        limit: int = 200,
        offset: int = 0,
    ) -> list[Repair]:
        stmt = self._base_query().join(Device, Repair.device_id == Device.id)

        if not include_cancelled:
            stmt = stmt.where(Repair.is_cancelled.is_(False))
        if start_date:
            stmt = stmt.where(Repair.repair_date >= start_date)
        if end_date:
            stmt = stmt.where(Repair.repair_date <= end_date)
        if factory_id:
            stmt = stmt.where(Repair.factory_id == factory_id)
        if line_id:
            stmt = stmt.where(Repair.line_id == line_id)
        if status:
            stmt = stmt.where(Repair.status == status)
        if problem_category:
            stmt = stmt.where(Repair.problem_category == problem_category)
        if mcid:
            stmt = stmt.where(func.upper(Device.mcid).like(f"%{mcid.strip().upper()}%"))
        if mac_address:
            cleaned = mac_address.strip().upper()
            stmt = stmt.where(func.upper(Device.mac_address).like(f"%{cleaned}%"))
        if search:
            pattern = f"%{search.strip().upper()}%"
            stmt = stmt.where(
                or_(
                    func.upper(Repair.repair_code).like(pattern),
                    func.upper(Device.mcid).like(pattern),
                    func.upper(Device.mac_address).like(pattern),
                    func.upper(Repair.problem).like(pattern),
                    func.upper(Repair.repair_action).like(pattern),
                )
            )

        stmt = (
            stmt.order_by(Repair.repair_date.desc(), Repair.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(stmt).unique().all())

    def create(self, repair: Repair) -> Repair:
        self.db.add(repair)
        self.db.flush()
        return repair

    def add_photo(
        self,
        *,
        repair_id: UUID,
        photo_type: str,
        file_path: str,
        original_filename: str,
        content_type: str,
        file_size: int,
        storage_backend: str = "local",
        minio_bucket: str | None = None,
        object_key: str | None = None,
        external_url: str | None = None,
    ) -> RepairPhoto:
        photo = RepairPhoto(
            repair_id=repair_id,
            photo_type=photo_type,
            file_path=file_path,
            original_filename=original_filename,
            content_type=content_type,
            file_size=file_size,
            storage_backend=storage_backend,
            minio_bucket=minio_bucket,
            object_key=object_key,
            external_url=external_url,
        )
        self.db.add(photo)
        self.db.flush()
        return photo

    def get_photo(self, repair_id: UUID, photo_id: UUID) -> RepairPhoto | None:
        stmt = select(RepairPhoto).where(
            RepairPhoto.id == photo_id,
            RepairPhoto.repair_id == repair_id,
        )
        return self.db.scalar(stmt)
