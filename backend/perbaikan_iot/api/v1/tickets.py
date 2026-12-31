from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from sqlalchemy.orm import Session

from perbaikan_iot.api.deps import get_current_user
from perbaikan_iot.core.database import get_db
from perbaikan_iot.models.user import User
from perbaikan_iot.schemas.homelab import (
    TicketCreate,
    TicketLogCreate,
    TicketLogResponse,
    TicketResponse,
    TicketUpdate,
)
from perbaikan_iot.services.ticket_service import TicketService

router = APIRouter(prefix="/tickets", tags=["Repair Tickets (Homelab)"])


@router.get("", response_model=list[TicketResponse])
def list_tickets(
    status_filter: str | None = Query(default=None, alias="status"),
    severity: str | None = Query(default=None),
    source_group: str | None = Query(default=None),
    device_serial: str | None = Query(default=None),
    search: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[TicketResponse]:
    return TicketService(db).list_tickets(
        status_filter=status_filter,
        severity=severity,
        source_group=source_group,
        device_serial=device_serial,
        search=search,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
def create_ticket(
    payload: TicketCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TicketResponse:
    return TicketService(db).create_ticket(payload, current_user)


@router.get("/{ticket_id}", response_model=TicketResponse)
def get_ticket(
    ticket_id: int,
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TicketResponse:
    return TicketService(db).get_ticket(ticket_id)


@router.patch("/{ticket_id}", response_model=TicketResponse)
def update_ticket(
    ticket_id: int,
    payload: TicketUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TicketResponse:
    return TicketService(db).update_ticket(ticket_id, payload, current_user)


@router.post(
    "/{ticket_id}/logs",
    response_model=TicketLogResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_ticket_log(
    ticket_id: int,
    payload: TicketLogCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TicketLogResponse:
    return TicketService(db).add_log(ticket_id, payload, current_user)


@router.post("/{ticket_id}/evidence", response_model=TicketResponse)
async def upload_ticket_evidence(
    ticket_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TicketResponse:
    return await TicketService(db).upload_evidence(ticket_id, file, current_user)
