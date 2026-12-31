from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from perbaikan_iot.models.device import Device
from perbaikan_iot.models.user import User
from perbaikan_iot.repositories.device_repo import DeviceRepository
from perbaikan_iot.repositories.factory_repo import FactoryRepository
from perbaikan_iot.repositories.repair_repo import RepairRepository
from perbaikan_iot.schemas.device import (
    DeviceCreate,
    DeviceLookupResponse,
    DeviceResponse,
    DeviceUpdate,
    normalize_mac,
    normalize_mcid,
    try_normalize_mac,
)
from perbaikan_iot.services.activity_log_service import record_activity
from perbaikan_iot.services.settings_service import SettingsService


def serialize_device(device: Device, repair_count: int = 0) -> DeviceResponse:
    return DeviceResponse(
        id=device.id,
        mcid=device.mcid,
        mac_address=device.mac_address,
        factory_id=device.factory_id,
        factory_name=device.factory.name,
        factory_code=device.factory.code,
        line_id=device.line_id,
        line_name=device.line.name,
        line_code=device.line.code,
        status=device.status,
        notes=device.notes,
        repair_count=repair_count,
        created_at=device.created_at,
        updated_at=device.updated_at,
    )


class DeviceService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = DeviceRepository(db)
        self.factories = FactoryRepository(db)
        self.repairs = RepairRepository(db)
        self.settings_svc = SettingsService(db)

    def _validate_factory_and_line(self, factory_id: UUID, line_id: UUID) -> None:
        factory = self.factories.get_factory(factory_id)
        if not factory:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Factory not found.",
            )
        line = self.factories.get_line(line_id)
        if not line:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Line not found.",
            )
        if line.factory_id != factory_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Selected line does not belong to the selected factory.",
            )

    def list_devices(
        self,
        *,
        search: str | None = None,
        factory_id: UUID | None = None,
        line_id: UUID | None = None,
        status_filter: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[DeviceResponse]:
        devices = self.repo.list_devices(
            search=search,
            factory_id=factory_id,
            line_id=line_id,
            status=status_filter,
            limit=limit,
            offset=offset,
        )
        counts = self.repo.get_repair_counts([d.id for d in devices])
        return [serialize_device(d, counts.get(d.id, 0)) for d in devices]

    def get_device(self, device_id: UUID) -> DeviceResponse:
        device = self.repo.get_by_id(device_id)
        if not device:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Device not found.",
            )
        counts = self.repo.get_repair_counts([device.id])
        return serialize_device(device, counts.get(device.id, 0))

    def lookup_device(
        self,
        *,
        mcid: str | None = None,
        mac_address: str | None = None,
        q: str | None = None,
    ) -> DeviceLookupResponse:
        device: Device | None = None

        norm_mcid = normalize_mcid(mcid)
        norm_mac: str | None = None
        if mac_address and mac_address.strip():
            try:
                norm_mac = normalize_mac(mac_address)
            except ValueError as exc:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=str(exc),
                ) from exc

        if not norm_mcid and not norm_mac and q and q.strip():
            candidate_mac = try_normalize_mac(q)
            if candidate_mac:
                device = self.repo.get_by_mac(candidate_mac)
            if device is None:
                candidate_mcid = normalize_mcid(q)
                if candidate_mcid:
                    device = self.repo.get_by_mcid(candidate_mcid)
        else:
            if not norm_mcid and not norm_mac:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Provide at least one lookup parameter: mcid, mac_address, or q.",
                )
            if norm_mcid:
                device = self.repo.get_by_mcid(norm_mcid)
            if device is None and norm_mac:
                device = self.repo.get_by_mac(norm_mac)

        if device is None:
            return DeviceLookupResponse(found=False, device=None, recent_repairs=[])

        repairs = self.repairs.list_by_device(device.id)
        recent = [
            {
                "id": str(r.id),
                "repair_code": r.repair_code,
                "repair_date": r.repair_date.isoformat(),
                "problem_category": r.problem_category,
                "problem": r.problem,
                "repair_action": r.repair_action,
                "status": r.status,
                "technician_username": r.technician.username,
                "photo_count": len(r.photos),
            }
            for r in repairs[:5]
        ]
        return DeviceLookupResponse(
            found=True,
            device=serialize_device(device, len(repairs)),
            recent_repairs=recent,
        )

    def register_device(self, payload: DeviceCreate, actor: User) -> DeviceResponse:
        if actor.role != "admin":
            cfg = self.settings_svc.get_settings()
            if not cfg.allow_technician_device_registration:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Device registration by technicians is currently disabled by policy.",
                )

        self._validate_factory_and_line(payload.factory_id, payload.line_id)

        if payload.mcid and self.repo.get_by_mcid(payload.mcid):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Device with MCID '{payload.mcid}' is already registered.",
            )
        if payload.mac_address and self.repo.get_by_mac(payload.mac_address):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Device with MAC Address '{payload.mac_address}' is already registered.",
            )

        device = self.repo.create(
            mcid=payload.mcid,
            mac_address=payload.mac_address,
            factory_id=payload.factory_id,
            line_id=payload.line_id,
            status=payload.status,
            notes=payload.notes,
        )
        record_activity(
            self.db,
            user_id=actor.id,
            action="device_registered",
            entity_type="device",
            entity_id=str(device.id),
            description=(
                f"Registered device MCID={device.mcid or 'N/A'}, "
                f"MAC={device.mac_address or 'N/A'}."
            ),
        )
        self.db.commit()
        loaded = self.repo.get_by_id(device.id)
        assert loaded is not None
        return serialize_device(loaded, 0)

    def update_device(
        self, device_id: UUID, payload: DeviceUpdate, actor: User
    ) -> DeviceResponse:
        device = self.repo.get_by_id(device_id)
        if not device:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Device not found.",
            )

        fields_set = payload.model_fields_set
        new_mcid = payload.mcid if "mcid" in fields_set else device.mcid
        new_mac = payload.mac_address if "mac_address" in fields_set else device.mac_address

        if not new_mcid and not new_mac:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Device must keep at least one identifier (MCID or MAC Address).",
            )

        identity_changes: list[str] = []
        if "mcid" in fields_set and payload.mcid != device.mcid:
            if payload.mcid is not None:
                existing = self.repo.get_by_mcid(payload.mcid)
                if existing and existing.id != device.id:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail=f"MCID '{payload.mcid}' is already assigned to another device.",
                    )
            identity_changes.append(f"MCID: {device.mcid or 'NULL'} -> {payload.mcid or 'NULL'}")
            device.mcid = payload.mcid

        if "mac_address" in fields_set and payload.mac_address != device.mac_address:
            if payload.mac_address is not None:
                existing = self.repo.get_by_mac(payload.mac_address)
                if existing and existing.id != device.id:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail=f"MAC Address '{payload.mac_address}' is already assigned to another device.",
                    )
            identity_changes.append(
                f"MAC: {device.mac_address or 'NULL'} -> {payload.mac_address or 'NULL'}"
            )
            device.mac_address = payload.mac_address

        new_factory_id = payload.factory_id if payload.factory_id is not None else device.factory_id
        new_line_id = payload.line_id if payload.line_id is not None else device.line_id
        if new_factory_id != device.factory_id or new_line_id != device.line_id:
            self._validate_factory_and_line(new_factory_id, new_line_id)
            device.factory_id = new_factory_id
            device.line_id = new_line_id

        if payload.status is not None:
            device.status = payload.status
        if "notes" in fields_set:
            device.notes = payload.notes

        if identity_changes:
            record_activity(
                self.db,
                user_id=actor.id,
                action="device_identity_updated",
                entity_type="device",
                entity_id=str(device.id),
                description="Device identity changed: " + "; ".join(identity_changes),
            )
        else:
            record_activity(
                self.db,
                user_id=actor.id,
                action="device_updated",
                entity_type="device",
                entity_id=str(device.id),
                description=(
                    f"Updated device MCID={device.mcid or 'N/A'}, "
                    f"MAC={device.mac_address or 'N/A'}."
                ),
            )

        self.db.commit()
        reloaded = self.repo.get_by_id(device.id)
        assert reloaded is not None
        counts = self.repo.get_repair_counts([reloaded.id])
        return serialize_device(reloaded, counts.get(reloaded.id, 0))
