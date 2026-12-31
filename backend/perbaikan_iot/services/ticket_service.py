import hmac
import logging
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from perbaikan_iot.core.config import settings
from perbaikan_iot.core.storage import PhotoValidationError, validate_and_save_photo
from perbaikan_iot.models.ticket import RepairTicket
from perbaikan_iot.models.user import User
from perbaikan_iot.repositories.device_repo import DeviceRepository
from perbaikan_iot.repositories.ticket_repo import TicketRepository
from perbaikan_iot.schemas.homelab import (
    AaronWebhookPayload,
    AaronWebhookResponse,
    TicketCreate,
    TicketLogCreate,
    TicketLogResponse,
    TicketResponse,
    TicketUpdate,
)
from perbaikan_iot.services.aaron_client import AaronCoreError, get_aaron_client
from perbaikan_iot.services.activity_log_service import record_activity

logger = logging.getLogger(__name__)


def serialize_ticket(ticket: RepairTicket) -> TicketResponse:
    return TicketResponse(
        id=ticket.id,
        ticket_code=ticket.ticket_code,
        device_serial=ticket.device_serial,
        device_id=ticket.device_id,
        linked_repair_id=ticket.linked_repair_id,
        source_group=ticket.source_group,
        source_rule=ticket.source_rule,
        severity=ticket.severity,
        status=ticket.status,
        title=ticket.title,
        description=ticket.description,
        diagnosis=ticket.diagnosis,
        resolution=ticket.resolution,
        assigned_to=ticket.assigned_to,
        reported_by=ticket.reported_by,
        evidence_urls=list(ticket.evidence_urls or []),
        metadata=dict(ticket.meta_data or {}),
        opened_at=ticket.opened_at,
        resolved_at=ticket.resolved_at,
        updated_at=ticket.updated_at,
        logs=[TicketLogResponse.model_validate(l) for l in (ticket.logs or [])],
    )


class TicketService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = TicketRepository(db)
        self.devices = DeviceRepository(db)

    def _generate_ticket_code(self) -> str:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
        for _ in range(20):
            candidate = f"RPR-{stamp}-{uuid4().hex[:6].upper()}"
            if not self.repo.get_by_code(candidate):
                return candidate
        return f"RPR-{stamp}-{uuid4().hex[:10].upper()}"

    def handle_aaron_webhook(
        self,
        payload: AaronWebhookPayload,
        x_webhook_secret: str | None = None,
    ) -> AaronWebhookResponse:
        if settings.WEBHOOK_SECRET:
            provided = x_webhook_secret or ""
            if not hmac.compare_digest(provided, settings.WEBHOOK_SECRET):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid X-Webhook-Secret header.",
                )

        raw_serial = payload.device_id or payload.MCID or payload.device_serial or "UNKNOWN"
        device_serial = str(raw_serial).strip().upper()[:64] or "UNKNOWN"
        rule_name = str(payload.rule_name or payload.title or "Aaron Alert").strip()[:120]
        source_group = str(payload.source_group or "eternal").strip().lower()[:32]
        severity = payload.severity or "high"
        message = str(payload.message or "").strip()

        existing = self.repo.find_open_duplicate(device_serial, rule_name)
        if existing:
            return AaronWebhookResponse(
                ok=True,
                deduplicated=True,
                ticket_code=existing.ticket_code,
                ticket_id=existing.id,
                device_serial=existing.device_serial,
            )

        linked_device = self.devices.get_by_mcid(device_serial)
        ticket_code = self._generate_ticket_code()
        meta = dict(payload.metadata or {})
        if payload.model_extra:
            meta.setdefault("raw_extra", dict(payload.model_extra))

        ticket = RepairTicket(
            ticket_code=ticket_code,
            device_serial=device_serial,
            device_id=linked_device.id if linked_device else None,
            source_group=source_group,
            source_rule=rule_name,
            severity=severity,
            status="open",
            title=rule_name[:180],
            description=message,
            reported_by="aaron-brain",
            evidence_urls=[],
            meta_data=meta,
        )
        self.repo.create_ticket(ticket)
        self.repo.add_log(
            ticket_id=ticket.id,
            actor="aaron-brain",
            action_type="created",
            new_status="open",
            message=f"Auto-tiket dari Aaron Rule: {rule_name}" + (f" — {message}" if message else ""),
        )
        self.db.commit()

        aaron = get_aaron_client()
        if aaron.is_configured():
            topic = aaron.build_event_topic(device_serial, "ticket_created")
            aaron.publish_mqtt(
                topic,
                {
                    "MCID": device_serial,
                    "device_serial": device_serial,
                    "event": "ticket_created",
                    "ticket_code": ticket_code,
                    "status": "open",
                    "severity": severity,
                    "summary": rule_name,
                    "time": datetime.now(timezone.utc).isoformat(),
                },
            )

        return AaronWebhookResponse(
            ok=True,
            deduplicated=False,
            ticket_code=ticket_code,
            ticket_id=ticket.id,
            device_serial=device_serial,
        )

    def list_tickets(
        self,
        *,
        status_filter: str | None = None,
        severity: str | None = None,
        source_group: str | None = None,
        device_serial: str | None = None,
        search: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[TicketResponse]:
        items = self.repo.list_tickets(
            status=status_filter,
            severity=severity,
            source_group=source_group,
            device_serial=device_serial,
            search=search,
            limit=limit,
            offset=offset,
        )
        return [serialize_ticket(t) for t in items]

    def get_ticket(self, ticket_id: int) -> TicketResponse:
        ticket = self.repo.get_ticket(ticket_id)
        if not ticket:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found.")
        return serialize_ticket(ticket)

    def create_ticket(self, payload: TicketCreate, actor: User) -> TicketResponse:
        serial = payload.device_serial.strip().upper()
        linked_device = self.devices.get_by_mcid(serial)
        ticket_code = self._generate_ticket_code()

        ticket = RepairTicket(
            ticket_code=ticket_code,
            device_serial=serial,
            device_id=linked_device.id if linked_device else None,
            linked_repair_id=payload.linked_repair_id,
            source_group=payload.source_group,
            source_rule=payload.source_rule.strip(),
            severity=payload.severity,
            status="open",
            title=payload.title.strip(),
            description=payload.description.strip(),
            assigned_to=payload.assigned_to.strip(),
            reported_by=actor.username,
            evidence_urls=[],
            meta_data=dict(payload.metadata or {}),
        )
        self.repo.create_ticket(ticket)
        self.repo.add_log(
            ticket_id=ticket.id,
            actor=actor.username,
            action_type="created",
            new_status="open",
            message=f"Ticket created manually: {ticket.title}",
        )
        record_activity(
            self.db,
            user_id=actor.id,
            action="ticket_created",
            entity_type="repair_ticket",
            entity_id=str(ticket.id),
            description=f"Created ticket {ticket_code} for {serial} ({ticket.severity}).",
        )
        self.db.commit()

        aaron = get_aaron_client()
        if aaron.is_configured():
            aaron.publish_mqtt(
                aaron.build_event_topic(serial, "ticket_created"),
                {
                    "MCID": serial,
                    "device_serial": serial,
                    "event": "ticket_created",
                    "ticket_code": ticket_code,
                    "status": "open",
                    "severity": ticket.severity,
                    "technician": actor.username,
                    "summary": ticket.title,
                    "time": datetime.now(timezone.utc).isoformat(),
                },
            )

        loaded = self.repo.get_ticket(ticket.id)
        assert loaded is not None
        return serialize_ticket(loaded)

    def update_ticket(self, ticket_id: int, payload: TicketUpdate, actor: User) -> TicketResponse:
        ticket = self.repo.get_ticket(ticket_id)
        if not ticket:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found.")

        old_status = ticket.status
        if payload.severity is not None:
            ticket.severity = payload.severity
        if payload.title is not None:
            ticket.title = payload.title.strip()
        if payload.description is not None:
            ticket.description = payload.description.strip()
        if payload.diagnosis is not None:
            ticket.diagnosis = payload.diagnosis.strip()
        if payload.resolution is not None:
            ticket.resolution = payload.resolution.strip()
        if payload.assigned_to is not None:
            ticket.assigned_to = payload.assigned_to.strip()
        if "linked_repair_id" in payload.model_fields_set:
            ticket.linked_repair_id = payload.linked_repair_id

        status_changed = False
        if payload.status is not None and payload.status != old_status:
            ticket.status = payload.status
            status_changed = True
            if payload.status in {"resolved", "closed"} and ticket.resolved_at is None:
                ticket.resolved_at = datetime.now(timezone.utc)
            elif payload.status in {"open", "in_progress", "waiting_part"}:
                ticket.resolved_at = None

            self.repo.add_log(
                ticket_id=ticket.id,
                actor=actor.username,
                action_type="status_change",
                old_status=old_status,
                new_status=ticket.status,
                message=f"Status changed from '{old_status}' to '{ticket.status}'.",
            )
            record_activity(
                self.db,
                user_id=actor.id,
                action="ticket_status_changed",
                entity_type="repair_ticket",
                entity_id=str(ticket.id),
                description=f"Ticket {ticket.ticket_code} status: {old_status} -> {ticket.status}.",
            )

        self.db.commit()

        if status_changed:
            aaron = get_aaron_client()
            if aaron.is_configured():
                event = (
                    "ticket_resolved"
                    if ticket.status in {"resolved", "closed"}
                    else "ticket_updated"
                )
                aaron.publish_mqtt(
                    aaron.build_event_topic(ticket.device_serial, event),
                    {
                        "MCID": ticket.device_serial,
                        "device_serial": ticket.device_serial,
                        "event": event,
                        "ticket_code": ticket.ticket_code,
                        "status": ticket.status,
                        "technician": actor.username,
                        "summary": ticket.resolution or ticket.title,
                        "time": datetime.now(timezone.utc).isoformat(),
                    },
                )

        reloaded = self.repo.get_ticket(ticket.id)
        assert reloaded is not None
        return serialize_ticket(reloaded)

    def add_log(self, ticket_id: int, payload: TicketLogCreate, actor: User) -> TicketLogResponse:
        ticket = self.repo.get_ticket(ticket_id)
        if not ticket:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found.")

        entry = self.repo.add_log(
            ticket_id=ticket.id,
            actor=actor.username,
            action_type=payload.action_type,
            message=payload.message.strip(),
        )
        self.db.commit()
        self.db.refresh(entry)

        aaron = get_aaron_client()
        if aaron.is_configured():
            aaron.ingest_mqtt(
                aaron.build_event_topic(ticket.device_serial, "note"),
                {
                    "MCID": ticket.device_serial,
                    "event": payload.action_type,
                    "ticket_code": ticket.ticket_code,
                    "actor": actor.username,
                    "note": payload.message.strip(),
                },
            )

        return TicketLogResponse.model_validate(entry)

    async def upload_evidence(
        self,
        ticket_id: int,
        file: UploadFile,
        actor: User,
    ) -> TicketResponse:
        ticket = self.repo.get_ticket(ticket_id)
        if not ticket:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found.")

        content = await file.read(settings.max_photo_bytes + 1)
        safe_name = Path(file.filename or "evidence").name[:255]
        # Reuse Pillow validation via local temp/safe save helper
        try:
            rel_path, content_type, file_size = validate_and_save_photo(
                repair_id=uuid4(),
                photo_type="before",
                content=content,
                storage_root=settings.photo_storage_path / "tickets" / str(ticket.id),
                max_bytes=settings.max_photo_bytes,
            )
        except PhotoValidationError as exc:
            raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

        evidence_entry: dict[str, str | int] = {
            "filename": safe_name,
            "content_type": content_type,
            "size": file_size,
            "storage_backend": "local",
            "path": f"tickets/{ticket.id}/{rel_path}",
            "url": "",
        }

        aaron = get_aaron_client()
        mode = settings.PHOTO_STORAGE_MODE.lower()
        if mode == "aaron" or (mode == "auto" and aaron.is_configured()):
            try:
                uploaded = aaron.upload_storage(
                    bucket=settings.AARON_MINIO_BUCKET,
                    filename=f"{ticket.ticket_code}_{safe_name}",
                    content=content,
                    content_type=content_type,
                )
                evidence_entry["storage_backend"] = "aaron_minio"
                evidence_entry["bucket"] = str(uploaded.get("bucket") or settings.AARON_MINIO_BUCKET)
                evidence_entry["object_key"] = str(
                    uploaded.get("object_key") or uploaded.get("key") or uploaded.get("filename") or ""
                )
                evidence_entry["url"] = str(uploaded.get("url") or uploaded.get("public_url") or "")
            except AaronCoreError as exc:
                if mode == "aaron":
                    raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
                logger.warning("Falling back to local ticket evidence storage: %s", exc.detail)

        urls = list(ticket.evidence_urls or [])
        urls.append(evidence_entry)
        ticket.evidence_urls = urls
        self.repo.add_log(
            ticket_id=ticket.id,
            actor=actor.username,
            action_type="photo_added",
            message=f"Uploaded evidence '{safe_name}' ({evidence_entry['storage_backend']}).",
        )
        self.db.commit()

        reloaded = self.repo.get_ticket(ticket.id)
        assert reloaded is not None
        return serialize_ticket(reloaded)
