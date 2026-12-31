from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from perbaikan_iot.api.deps import get_current_user
from perbaikan_iot.core.database import get_db
from perbaikan_iot.models.user import User
from perbaikan_iot.schemas.device import (
    DeviceCreate,
    DeviceLookupResponse,
    DeviceResponse,
    DeviceUpdate,
)
from perbaikan_iot.schemas.repair import RepairResponse
from perbaikan_iot.services.device_service import DeviceService
from perbaikan_iot.services.repair_service import RepairService

router = APIRouter(prefix="/devices", tags=["Devices"])


@router.get("", response_model=list[DeviceResponse])
def list_devices(
    search: str | None = Query(default=None),
    factory_id: UUID | None = Query(default=None),
    line_id: UUID | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[DeviceResponse]:
    return DeviceService(db).list_devices(
        search=search,
        factory_id=factory_id,
        line_id=line_id,
        status_filter=status_filter,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=DeviceResponse, status_code=status.HTTP_201_CREATED)
def register_device(
    payload: DeviceCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DeviceResponse:
    return DeviceService(db).register_device(payload, current_user)


# IMPORTANT: Registered before /{device_id} so 'lookup' is never parsed as a UUID.
@router.get("/lookup", response_model=DeviceLookupResponse)
def lookup_device(
    mcid: str | None = Query(default=None),
    mac_address: str | None = Query(default=None),
    q: str | None = Query(default=None),
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DeviceLookupResponse:
    return DeviceService(db).lookup_device(mcid=mcid, mac_address=mac_address, q=q)


@router.get("/{device_id}", response_model=DeviceResponse)
def get_device(
    device_id: UUID,
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DeviceResponse:
    return DeviceService(db).get_device(device_id)


@router.put("/{device_id}", response_model=DeviceResponse)
def update_device(
    device_id: UUID,
    payload: DeviceUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DeviceResponse:
    return DeviceService(db).update_device(device_id, payload, current_user)


@router.get("/{device_id}/repairs", response_model=list[RepairResponse])
def get_device_repairs(
    device_id: UUID,
    include_cancelled: bool = Query(default=False),
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[RepairResponse]:
    return RepairService(db).list_device_repairs(device_id, include_cancelled=include_cancelled)
