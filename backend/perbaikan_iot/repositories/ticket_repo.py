from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from perbaikan_iot.models.ticket import DeviceMaintenance, RepairTicket, RepairTicketLog


class TicketRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_ticket(self, ticket_id: int) -> RepairTicket | None:
        stmt = (
            select(RepairTicket)
            .options(selectinload(RepairTicket.logs))
            .where(RepairTicket.id == ticket_id)
        )
        return self.db.scalar(stmt)

    def get_by_code(self, ticket_code: str) -> RepairTicket | None:
        return self.db.scalar(
            select(RepairTicket).where(RepairTicket.ticket_code == ticket_code)
        )

    def find_open_duplicate(self, device_serial: str, source_rule: str) -> RepairTicket | None:
        stmt = (
            select(RepairTicket)
            .where(
                RepairTicket.device_serial == device_serial,
                RepairTicket.source_rule == source_rule,
                RepairTicket.status.in_(["open", "in_progress"]),
            )
            .order_by(RepairTicket.opened_at.desc())
            .limit(1)
        )
        return self.db.scalar(stmt)

    def list_tickets(
        self,
        *,
        status: str | None = None,
        severity: str | None = None,
        source_group: str | None = None,
        device_serial: str | None = None,
        search: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[RepairTicket]:
        stmt = select(RepairTicket).options(selectinload(RepairTicket.logs))
        if status:
            stmt = stmt.where(RepairTicket.status == status)
        if severity:
            stmt = stmt.where(RepairTicket.severity == severity)
        if source_group:
            stmt = stmt.where(RepairTicket.source_group == source_group)
        if device_serial:
            stmt = stmt.where(RepairTicket.device_serial.ilike(f"%{device_serial.strip()}%"))
        if search:
            pattern = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    RepairTicket.ticket_code.ilike(pattern),
                    RepairTicket.device_serial.ilike(pattern),
                    RepairTicket.title.ilike(pattern),
                    RepairTicket.source_rule.ilike(pattern),
                )
            )
        stmt = (
            stmt.order_by(RepairTicket.opened_at.desc(), RepairTicket.id.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(stmt).unique().all())

    def create_ticket(self, ticket: RepairTicket) -> RepairTicket:
        self.db.add(ticket)
        self.db.flush()
        return ticket

    def add_log(
        self,
        *,
        ticket_id: int,
        actor: str,
        action_type: str,
        message: str,
        old_status: str = "",
        new_status: str = "",
    ) -> RepairTicketLog:
        entry = RepairTicketLog(
            ticket_id=ticket_id,
            actor=actor,
            action_type=action_type,
            old_status=old_status,
            new_status=new_status,
            message=message,
        )
        self.db.add(entry)
        self.db.flush()
        return entry

    def get_maintenance(self, schedule_id: int) -> DeviceMaintenance | None:
        return self.db.get(DeviceMaintenance, schedule_id)

    def list_maintenance(
        self,
        *,
        device_serial: str | None = None,
        status: str | None = None,
    ) -> list[DeviceMaintenance]:
        stmt = select(DeviceMaintenance)
        if device_serial:
            stmt = stmt.where(DeviceMaintenance.device_serial.ilike(f"%{device_serial.strip()}%"))
        if status:
            stmt = stmt.where(DeviceMaintenance.status == status)
        stmt = stmt.order_by(DeviceMaintenance.next_due_at.asc(), DeviceMaintenance.id.asc())
        return list(self.db.scalars(stmt).all())

    def create_maintenance(self, item: DeviceMaintenance) -> DeviceMaintenance:
        self.db.add(item)
        self.db.flush()
        return item
