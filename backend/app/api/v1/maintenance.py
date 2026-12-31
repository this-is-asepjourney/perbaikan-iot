from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.homelab import (
    MaintenanceCompleteRequest,
    MaintenanceCreate,
    MaintenanceResponse,
    MaintenanceUpdate,
)
from app.services.maintenance_service import MaintenanceService

router = APIRouter(prefix="/maintenance", tags=["Preventive Maintenance"])


@router.get("", response_model=list[MaintenanceResponse])
def list_maintenance(
    device_serial: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[MaintenanceResponse]:
    return MaintenanceService(db).list_schedules(
        device_serial=device_serial,
        status_filter=status_filter,
    )


@router.post("", response_model=MaintenanceResponse, status_code=status.HTTP_201_CREATED)
def create_maintenance(
    payload: MaintenanceCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MaintenanceResponse:
    return MaintenanceService(db).create_schedule(payload, current_user)


@router.patch("/{schedule_id}", response_model=MaintenanceResponse)
def update_maintenance(
    schedule_id: int,
    payload: MaintenanceUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MaintenanceResponse:
    return MaintenanceService(db).update_schedule(schedule_id, payload, current_user)


@router.post("/{schedule_id}/complete", response_model=MaintenanceResponse)
def complete_maintenance(
    schedule_id: int,
    payload: MaintenanceCompleteRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MaintenanceResponse:
    return MaintenanceService(db).complete_schedule(schedule_id, payload, current_user)
