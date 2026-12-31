from datetime import date
from uuid import UUID, uuid4

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from perbaikan_iot.core.config import settings
from perbaikan_iot.models.device import Device
from perbaikan_iot.models.repair import Repair, RepairPhoto
from perbaikan_iot.models.user import User
from perbaikan_iot.repositories.device_repo import DeviceRepository
from perbaikan_iot.repositories.factory_repo import FactoryRepository
from perbaikan_iot.repositories.repair_repo import RepairRepository
from perbaikan_iot.schemas.repair import (
    RepairCancelRequest,
    RepairCreate,
    RepairPhotoResponse,
    RepairResponse,
    RepairUpdate,
)
from perbaikan_iot.services.aaron_client import get_aaron_client
from perbaikan_iot.services.activity_log_service import record_activity
from perbaikan_iot.services.settings_service import SettingsService


def serialize_photo(photo: RepairPhoto) -> RepairPhotoResponse:
    return RepairPhotoResponse(
        id=photo.id,
        repair_id=photo.repair_id,
        photo_type=photo.photo_type,
        original_filename=photo.original_filename,
        content_type=photo.content_type,
        file_size=photo.file_size,
        storage_backend=getattr(photo, "storage_backend", "local") or "local",
        minio_bucket=getattr(photo, "minio_bucket", None),
        object_key=getattr(photo, "object_key", None),
        external_url=getattr(photo, "external_url", None),
        download_url=f"{settings.API_V1_PREFIX}/repairs/{photo.repair_id}/photos/{photo.id}",
        created_at=photo.created_at,
    )


def serialize_repair(repair: Repair) -> RepairResponse:
    return RepairResponse(
        id=repair.id,
        repair_code=repair.repair_code,
        device_id=repair.device_id,
        mcid=repair.device.mcid,
        mac_address=repair.device.mac_address,
        factory_id=repair.factory_id,
        factory_name=repair.factory.name,
        factory_code=repair.factory.code,
        line_id=repair.line_id,
        line_name=repair.line.name,
        line_code=repair.line.code,
        technician_id=repair.technician_id,
        technician_username=repair.technician.username,
        technician_name=repair.technician.full_name,
        repair_date=repair.repair_date,
        problem_category=repair.problem_category,
        problem=repair.problem,
        repair_action=repair.repair_action,
        component_replaced=repair.component_replaced,
        status=repair.status,
        is_cancelled=repair.is_cancelled,
        cancelled_reason=repair.cancelled_reason,
        photos=[serialize_photo(p) for p in repair.photos],
        created_at=repair.created_at,
        updated_at=repair.updated_at,
    )


class RepairService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = RepairRepository(db)
        self.devices = DeviceRepository(db)
        self.factories = FactoryRepository(db)
        self.settings_svc = SettingsService(db)

    def _generate_repair_code(self, repair_date: date) -> str:
        prefix = f"REP-{repair_date.strftime('%Y%m%d')}-"
        for _ in range(20):
            candidate = f"{prefix}{uuid4().hex[:6].upper()}"
            if not self.repo.get_by_code(candidate):
                return candidate
        return f"{prefix}{uuid4().hex[:10].upper()}"

    def _validate_factory_and_line(self, factory_id: UUID, line_id: UUID) -> None:
        factory = self.factories.get_factory(factory_id)
        if not factory:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Factory not found.")
        line = self.factories.get_line(line_id)
        if not line:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Line not found.")
        if line.factory_id != factory_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Selected line does not belong to the selected factory.",
            )

    def _resolve_device(self, payload: RepairCreate) -> Device:
        device: Device | None = None
        if payload.device_id:
            device = self.devices.get_by_id(payload.device_id)
        elif payload.mcid:
            device = self.devices.get_by_mcid(payload.mcid)
            if device is None and payload.mac_address:
                device = self.devices.get_by_mac(payload.mac_address)
        elif payload.mac_address:
            device = self.devices.get_by_mac(payload.mac_address)

        if not device:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Device not found. Register the device first before creating a repair record.",
            )
        return device

    def create_repair(self, payload: RepairCreate, actor: User) -> RepairResponse:
        device = self._resolve_device(payload)
        self._validate_factory_and_line(payload.factory_id, payload.line_id)

        location_changed = (
            device.factory_id != payload.factory_id or device.line_id != payload.line_id
        )
        if location_changed:
            if not payload.update_device_location:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        "Submitted factory/line does not match the device's registered location. "
                        "Confirm update_device_location=true to relocate the device."
                    ),
                )
            old_loc = f"{device.factory.name}/{device.line.name}"
            device.factory_id = payload.factory_id
            device.line_id = payload.line_id
            new_factory = self.factories.get_factory(payload.factory_id)
            new_line = self.factories.get_line(payload.line_id)
            new_loc = f"{new_factory.name}/{new_line.name}" if new_factory and new_line else "updated"
            record_activity(
                self.db,
                user_id=actor.id,
                action="device_location_updated",
                entity_type="device",
                entity_id=str(device.id),
                description=f"Device location changed during repair: {old_loc} -> {new_loc}.",
            )

        repair = Repair(
            repair_code=self._generate_repair_code(payload.repair_date),
            device_id=device.id,
            technician_id=actor.id,  # Always derived from authenticated user
            factory_id=payload.factory_id,
            line_id=payload.line_id,
            repair_date=payload.repair_date,
            problem_category=payload.problem_category,
            problem=payload.problem,
            repair_action=payload.repair_action,
            component_replaced=payload.component_replaced,
            status=payload.status,
            is_cancelled=False,
        )
        self.repo.create(repair)

        record_activity(
            self.db,
            user_id=actor.id,
            action="repair_created",
            entity_type="repair",
            entity_id=str(repair.id),
            description=(
                f"Created repair {repair.repair_code} for device "
                f"MCID={device.mcid or 'N/A'} / MAC={device.mac_address or 'N/A'} "
                f"with status '{repair.status}'."
            ),
        )
        self.db.commit()
        loaded = self.repo.get_by_id(repair.id)
        assert loaded is not None
        aaron = get_aaron_client()
        if aaron.is_configured():
            serial = loaded.device.mcid or loaded.device.mac_address or str(loaded.device_id)
            aaron.publish_mqtt(
                aaron.build_event_topic(serial, "repair_created"),
                {
                    "MCID": serial,
                    "event": "repair_created",
                    "repair_code": loaded.repair_code,
                    "status": loaded.status,
                    "problem_category": loaded.problem_category,
                    "technician": actor.username,
                    "summary": loaded.problem[:180],
                },
            )
        return serialize_repair(loaded)

    def get_repair(self, repair_id: UUID) -> RepairResponse:
        repair = self.repo.get_by_id(repair_id)
        if not repair:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repair record not found.")
        return serialize_repair(repair)

    def list_device_repairs(
        self, device_id: UUID, include_cancelled: bool = False
    ) -> list[RepairResponse]:
        device = self.devices.get_by_id(device_id)
        if not device:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found.")
        repairs = self.repo.list_by_device(device_id, include_cancelled=include_cancelled)
        return [serialize_repair(r) for r in repairs]

    def list_repairs(
        self,
        *,
        start_date: date | None = None,
        end_date: date | None = None,
        factory_id: UUID | None = None,
        line_id: UUID | None = None,
        status_filter: str | None = None,
        problem_category: str | None = None,
        mcid: str | None = None,
        mac_address: str | None = None,
        search: str | None = None,
        include_cancelled: bool = False,
        limit: int = 200,
        offset: int = 0,
    ) -> list[RepairResponse]:
        repairs = self.repo.list_filtered(
            start_date=start_date,
            end_date=end_date,
            factory_id=factory_id,
            line_id=line_id,
            status=status_filter,
            problem_category=problem_category,
            mcid=mcid,
            mac_address=mac_address,
            search=search,
            include_cancelled=include_cancelled,
            limit=limit,
            offset=offset,
        )
        return [serialize_repair(r) for r in repairs]

    def update_repair(
        self, repair_id: UUID, payload: RepairUpdate, actor: User
    ) -> RepairResponse:
        repair = self.repo.get_by_id(repair_id)
        if not repair:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repair record not found.")
        if repair.is_cancelled:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cancelled repair records cannot be modified.",
            )

        if actor.role != "admin" and repair.technician_id != actor.id:
            cfg = self.settings_svc.get_settings()
            if not cfg.allow_technician_edit_any_repair:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You are not permitted to edit another technician's repair record.",
                )

        new_factory_id = payload.factory_id if payload.factory_id is not None else repair.factory_id
        new_line_id = payload.line_id if payload.line_id is not None else repair.line_id
        if new_factory_id != repair.factory_id or new_line_id != repair.line_id:
            self._validate_factory_and_line(new_factory_id, new_line_id)
            repair.factory_id = new_factory_id
            repair.line_id = new_line_id

        if payload.repair_date is not None:
            repair.repair_date = payload.repair_date
        if payload.problem_category is not None:
            repair.problem_category = payload.problem_category
        if payload.problem is not None:
            repair.problem = payload.problem
        if payload.repair_action is not None:
            repair.repair_action = payload.repair_action
        if "component_replaced" in payload.model_fields_set:
            repair.component_replaced = payload.component_replaced

        old_status = repair.status
        if payload.status is not None:
            if payload.status == "completed" and not repair.repair_action.strip():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Repair action is required before marking a repair as completed.",
                )
            repair.status = payload.status

        if payload.status is not None and payload.status != old_status:
            record_activity(
                self.db,
                user_id=actor.id,
                action="repair_status_changed",
                entity_type="repair",
                entity_id=str(repair.id),
                description=(
                    f"Repair {repair.repair_code} status changed: {old_status} -> {repair.status}."
                ),
            )
        else:
            record_activity(
                self.db,
                user_id=actor.id,
                action="repair_updated",
                entity_type="repair",
                entity_id=str(repair.id),
                description=f"Updated repair {repair.repair_code}.",
            )

        self.db.commit()
        reloaded = self.repo.get_by_id(repair.id)
        assert reloaded is not None
        if payload.status is not None and payload.status != old_status:
            aaron = get_aaron_client()
            if aaron.is_configured():
                serial = reloaded.device.mcid or reloaded.device.mac_address or str(reloaded.device_id)
                event = "repair_completed" if reloaded.status == "completed" else "repair_status_changed"
                aaron.publish_mqtt(
                    aaron.build_event_topic(serial, event),
                    {
                        "MCID": serial,
                        "event": event,
                        "repair_code": reloaded.repair_code,
                        "status": reloaded.status,
                        "technician": actor.username,
                        "summary": reloaded.repair_action[:180] or reloaded.problem[:180],
                    },
                )
        return serialize_repair(reloaded)

    def cancel_repair(
        self, repair_id: UUID, payload: RepairCancelRequest, actor: User
    ) -> RepairResponse:
        repair = self.repo.get_by_id(repair_id)
        if not repair:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repair record not found.")
        if repair.is_cancelled:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Repair record is already cancelled.",
            )

        old_status = repair.status
        repair.is_cancelled = True
        repair.status = "cancelled"
        repair.cancelled_reason = payload.reason

        record_activity(
            self.db,
            user_id=actor.id,
            action="repair_cancelled",
            entity_type="repair",
            entity_id=str(repair.id),
            description=(
                f"Cancelled repair {repair.repair_code} (previous status: {old_status}). "
                f"Reason: {payload.reason}"
            ),
        )
        self.db.commit()
        reloaded = self.repo.get_by_id(repair.id)
        assert reloaded is not None
        aaron = get_aaron_client()
        if aaron.is_configured():
            serial = reloaded.device.mcid or reloaded.device.mac_address or str(reloaded.device_id)
            aaron.publish_mqtt(
                aaron.build_event_topic(serial, "repair_cancelled"),
                {
                    "MCID": serial,
                    "event": "repair_cancelled",
                    "repair_code": reloaded.repair_code,
                    "status": "cancelled",
                    "technician": actor.username,
                    "summary": payload.reason[:180],
                },
            )
        return serialize_repair(reloaded)
