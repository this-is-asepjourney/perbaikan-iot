from datetime import date, datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import case, select
from sqlalchemy.orm import Session, joinedload

from perbaikan_iot.models.device import Device
from perbaikan_iot.models.plan import RepairPlanItem
from perbaikan_iot.models.user import User
from perbaikan_iot.schemas.plan import RepairPlanCreate, RepairPlanResponse, RepairPlanUpdate
from perbaikan_iot.services.activity_log_service import record_activity

JAKARTA_TZ = timezone(timedelta(hours=7))


def today_jakarta() -> date:
    return datetime.now(JAKARTA_TZ).date()


class PlanService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def _to_response(self, item: RepairPlanItem) -> RepairPlanResponse:
        device = item.device
        return RepairPlanResponse(
            id=item.id,
            plan_date=item.plan_date,
            device_serial=item.device_serial,
            device_id=item.device_id,
            ticket_id=item.ticket_id,
            priority=item.priority,
            status=item.status,
            assigned_to=item.assigned_to,
            notes=item.notes,
            created_by=item.created_by,
            created_at=item.created_at,
            updated_at=item.updated_at,
            device_status=device.status if device else None,
            factory_name=device.factory.name if device and device.factory else None,
            line_name=device.line.name if device and device.line else None,
        )

    def _find_device(self, device_id=None, serial: str | None = None) -> Device | None:
        if device_id is not None:
            return self.db.scalar(
                select(Device)
                .options(joinedload(Device.factory), joinedload(Device.line))
                .where(Device.id == device_id)
            )
        if serial:
            clean = serial.strip()
            return self.db.scalar(
                select(Device)
                .options(joinedload(Device.factory), joinedload(Device.line))
                .where((Device.mcid == clean) | (Device.mac_address == clean))
            )
        return None

    def list_plans(
        self,
        *,
        plan_date: date | None = None,
        status_filter: str | None = None,
    ) -> list[RepairPlanResponse]:
        target_date = plan_date or today_jakarta()
        priority_order = case(
            (RepairPlanItem.priority == "high", 1),
            (RepairPlanItem.priority == "medium", 2),
            else_=3,
        )
        stmt = (
            select(RepairPlanItem)
            .options(
                joinedload(RepairPlanItem.device).joinedload(Device.factory),
                joinedload(RepairPlanItem.device).joinedload(Device.line),
            )
            .where(RepairPlanItem.plan_date == target_date)
        )
        if status_filter:
            stmt = stmt.where(RepairPlanItem.status == status_filter)
        stmt = stmt.order_by(priority_order.asc(), RepairPlanItem.created_at.asc())
        items = list(self.db.scalars(stmt).unique().all())
        return [self._to_response(item) for item in items]

    def create_plan_item(self, payload: RepairPlanCreate, current_user: User) -> RepairPlanResponse:
        target_date = payload.plan_date or today_jakarta()
        serial = payload.device_serial.strip()
        if not serial:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="device_serial is required.",
            )

        existing = self.db.scalar(
            select(RepairPlanItem).where(
                RepairPlanItem.plan_date == target_date,
                RepairPlanItem.device_serial == serial,
            )
        )
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Device '{serial}' is already planned for {target_date.isoformat()}.",
            )

        device = self._find_device(device_id=payload.device_id, serial=serial)
        item = RepairPlanItem(
            plan_date=target_date,
            device_serial=serial,
            device_id=device.id if device else payload.device_id,
            ticket_id=payload.ticket_id,
            priority=payload.priority,
            status="planned",
            assigned_to=payload.assigned_to.strip(),
            notes=payload.notes.strip(),
            created_by=current_user.username,
        )
        self.db.add(item)
        self.db.flush()

        record_activity(
            self.db,
            user_id=current_user.id,
            action="plan.create",
            description=f"Added device '{serial}' to repair plan for {target_date.isoformat()}",
            entity_type="repair_plan",
            entity_id=str(item.id),
        )
        self.db.commit()
        self.db.refresh(item)
        if device is not None:
            item.device = device
        return self._to_response(item)

    def update_plan_item(
        self,
        plan_id: int,
        payload: RepairPlanUpdate,
        current_user: User,
    ) -> RepairPlanResponse:
        item = self.db.scalar(
            select(RepairPlanItem)
            .options(
                joinedload(RepairPlanItem.device).joinedload(Device.factory),
                joinedload(RepairPlanItem.device).joinedload(Device.line),
            )
            .where(RepairPlanItem.id == plan_id)
        )
        if item is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Plan item not found.")

        if payload.priority is not None:
            item.priority = payload.priority
        if payload.status is not None:
            item.status = payload.status
        if payload.assigned_to is not None:
            item.assigned_to = payload.assigned_to.strip()
        if payload.notes is not None:
            item.notes = payload.notes.strip()

        record_activity(
            self.db,
            user_id=current_user.id,
            action="plan.update",
            description=f"Updated repair plan item #{item.id} ({item.device_serial}) -> {item.status}",
            entity_type="repair_plan",
            entity_id=str(item.id),
        )
        self.db.commit()
        self.db.refresh(item)
        return self._to_response(item)

    def delete_plan_item(self, plan_id: int, current_user: User) -> None:
        item = self.db.get(RepairPlanItem, plan_id)
        if item is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Plan item not found.")

        serial = item.device_serial
        plan_date = item.plan_date.isoformat()
        self.db.delete(item)
        record_activity(
            self.db,
            user_id=current_user.id,
            action="plan.delete",
            description=f"Removed device '{serial}' from repair plan for {plan_date}",
            entity_type="repair_plan",
            entity_id=str(plan_id),
        )
        self.db.commit()
