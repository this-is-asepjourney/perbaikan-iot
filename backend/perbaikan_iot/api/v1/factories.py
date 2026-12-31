from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from perbaikan_iot.api.deps import get_current_user, require_admin
from perbaikan_iot.core.database import get_db
from perbaikan_iot.models.user import User
from perbaikan_iot.schemas.factory import (
    FactoryCreate,
    FactoryResponse,
    FactoryUpdate,
    LineCreate,
    LineResponse,
    LineUpdate,
)
from perbaikan_iot.services.factory_service import FactoryService

router = APIRouter(prefix="/factories", tags=["Factories & Lines"])


@router.get("", response_model=list[FactoryResponse])
def list_factories(
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[FactoryResponse]:
    return FactoryService(db).list_factories()


@router.post("", response_model=FactoryResponse, status_code=status.HTTP_201_CREATED)
def create_factory(
    payload: FactoryCreate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> FactoryResponse:
    return FactoryService(db).create_factory(payload, admin)


@router.put("/{factory_id}", response_model=FactoryResponse)
def update_factory(
    factory_id: UUID,
    payload: FactoryUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> FactoryResponse:
    return FactoryService(db).update_factory(factory_id, payload, admin)


@router.get("/{factory_id}/lines", response_model=list[LineResponse])
def list_lines(
    factory_id: UUID,
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[LineResponse]:
    return FactoryService(db).list_lines(factory_id)


@router.post(
    "/{factory_id}/lines",
    response_model=LineResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_line(
    factory_id: UUID,
    payload: LineCreate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> LineResponse:
    return FactoryService(db).create_line(factory_id, payload, admin)


@router.put("/{factory_id}/lines/{line_id}", response_model=LineResponse)
def update_line(
    factory_id: UUID,
    line_id: UUID,
    payload: LineUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> LineResponse:
    return FactoryService(db).update_line(factory_id, line_id, payload, admin)
