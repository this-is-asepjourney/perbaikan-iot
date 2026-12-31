from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from perbaikan_iot.models.ticket import DeviceMaintenance
from perbaikan_iot.models.user import User
from perbaikan_iot.repositories.ticket_repo import TicketRepository
from perbaikan_iot.schemas.homelab import (
    MaintenanceCompleteRequest,
    MaintenanceCreate,
    MaintenanceResponse,
    MaintenanceUpdate,
)
from perbaikan_iot.services.aaron_client import get_aaron_client
from perbaikan_iot.services.activity_log_service import record_activity


def _effective_status(item: DeviceMaintenance) -> str:
    if item.status == "paused":
        return "paused"
    due = item.next_due_at
    if due.tzinfo is None:
        due = due.replace(tzinfo=timezone.utc)
    now = datetime.now(timezone.utc)
    if due < now:
        return "overdue"
    if due <= now + timedelta(days=3):
        return "due"
    return "scheduled"


def serialize_maintenance(item: DeviceMaintenance) -> MaintenanceResponse:
    return MaintenanceResponse(
        id=item.id,
        device_serial=item.device_serial,
        task_name=item.task_name,
        interval_days=item.interval_days,
        last_done_at=item.last_done_at,
        next_due_at=item.next_due_at,
        assigned_to=item.assigned_to,
        status=item.status,
        effective_status=_effective_status(item),
        notes=item.notes,
        created_at=item.created_at,
        updated_at=item.updated_at,
    )


class MaintenanceService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = TicketRepository(db)

    def list_schedules(
        self,
        *,
        device_serial: str | None = None,
        status_filter: str | None = None,
    ) -> list[MaintenanceResponse]:
        rows = self.repo.list_maintenance(device_serial=device_serial, status=status_filter)
        return [serialize_maintenance(r) for r in rows]

    def create_schedule(self, payload: MaintenanceCreate, actor: User) -> MaintenanceResponse:
        serial = payload.device_serial.strip().upper()
        item = DeviceMaintenance(
            device_serial=serial,
            task_name=payload.task_name.strip(),
            interval_days=payload.interval_days,
            next_due_at=payload.next_due_at,
            assigned_to=payload.assigned_to.strip(),
            status="scheduled",
            notes=payload.notes.strip(),
        )
        self.repo.create_maintenance(item)
        record_activity(
            self.db,
            user_id=actor.id,
            action="maintenance_created",
            entity_type="device_maintenance",
            entity_id=str(item.id),
            description=f"Scheduled '{item.task_name}' for {serial} every {item.interval_days} days.",
        )
        self.db.commit()
        self.db.refresh(item)
        return serialize_maintenance(item)

    def update_schedule(
        self, schedule_id: int, payload: MaintenanceUpdate, actor: User
    ) -> MaintenanceResponse:
        item = self.repo.get_maintenance(schedule_id)
        if not item:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Maintenance schedule not found.",
            )
        if payload.task_name is not None:
            item.task_name = payload.task_name.strip()
        if payload.interval_days is not None:
            item.interval_days = payload.interval_days
        if payload.next_due_at is not None:
            item.next_due_at = payload.next_due_at
        if payload.assigned_to is not None:
            item.assigned_to = payload.assigned_to.strip()
        if payload.status is not None:
            item.status = payload.status
        if payload.notes is not None:
            item.notes = payload.notes.strip()

        record_activity(
            self.db,
            user_id=actor.id,
            action="maintenance_updated",
            entity_type="device_maintenance",
            entity_id=str(item.id),
            description=f"Updated maintenance schedule '{item.task_name}' for {item.device_serial}.",
        )
        self.db.commit()
        self.db.refresh(item)
        return serialize_maintenance(item)

    def complete_schedule(
        self,
        schedule_id: int,
        payload: MaintenanceCompleteRequest,
        actor: User,
    ) -> MaintenanceResponse:
        item = self.repo.get_maintenance(schedule_id)
        if not item:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Maintenance schedule not found.",
            )
        now = datetime.now(timezone.utc)
        item.last_done_at = now
        item.next_due_at = now + timedelta(days=item.interval_days)
        item.status = "scheduled"
        if payload.notes.strip():
            item.notes = payload.notes.strip()

        record_activity(
            self.db,
            user_id=actor.id,
            action="maintenance_completed",
            entity_type="device_maintenance",
            entity_id=str(item.id),
            description=(
                f"Completed maintenance '{item.task_name}' for {item.device_serial}. "
                f"Next due: {item.next_due_at.date().isoformat()}."
            ),
        )
        self.db.commit()
        self.db.refresh(item)

        aaron = get_aaron_client()
        if aaron.is_configured():
            aaron.publish_mqtt(
                aaron.build_event_topic(item.device_serial, "maintenance_done"),
                {
                    "MCID": item.device_serial,
                    "event": "maintenance_done",
                    "task_name": item.task_name,
                    "technician": actor.username,
                    "next_due_at": item.next_due_at.isoformat(),
                },
            )

        return serialize_maintenance(item)
