from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from perbaikan_iot.api.deps import get_current_user, require_admin
from perbaikan_iot.core.database import get_db
from perbaikan_iot.models.user import User
from perbaikan_iot.schemas.repair import (
    RepairCancelRequest,
    RepairCreate,
    RepairPhotoResponse,
    RepairResponse,
    RepairUpdate,
)
from perbaikan_iot.services.photo_service import PhotoService
from perbaikan_iot.services.repair_service import RepairService

router = APIRouter(prefix="/repairs", tags=["Repairs"])


@router.post("", response_model=RepairResponse, status_code=status.HTTP_201_CREATED)
def create_repair(
    payload: RepairCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RepairResponse:
    return RepairService(db).create_repair(payload, current_user)


@router.get("", response_model=list[RepairResponse])
def list_repairs(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    factory_id: UUID | None = Query(default=None),
    line_id: UUID | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    problem_category: str | None = Query(default=None),
    mcid: str | None = Query(default=None),
    mac_address: str | None = Query(default=None),
    search: str | None = Query(default=None),
    include_cancelled: bool = Query(default=False),
    limit: int = Query(default=200, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[RepairResponse]:
    return RepairService(db).list_repairs(
        start_date=start_date,
        end_date=end_date,
        factory_id=factory_id,
        line_id=line_id,
        status_filter=status_filter,
        problem_category=problem_category,
        mcid=mcid,
        mac_address=mac_address,
        search=search,
        include_cancelled=include_cancelled,
        limit=limit,
        offset=offset,
    )


@router.get("/{repair_id}", response_model=RepairResponse)
def get_repair(
    repair_id: UUID,
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RepairResponse:
    return RepairService(db).get_repair(repair_id)


@router.patch("/{repair_id}", response_model=RepairResponse)
def update_repair(
    repair_id: UUID,
    payload: RepairUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RepairResponse:
    return RepairService(db).update_repair(repair_id, payload, current_user)


@router.post("/{repair_id}/cancel", response_model=RepairResponse)
def cancel_repair(
    repair_id: UUID,
    payload: RepairCancelRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> RepairResponse:
    return RepairService(db).cancel_repair(repair_id, payload, admin)


@router.post(
    "/{repair_id}/photos",
    response_model=RepairPhotoResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_repair_photo(
    repair_id: UUID,
    photo_type: str = Form(...),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RepairPhotoResponse:
    return await PhotoService(db).upload_photo(
        repair_id=repair_id,
        photo_type=photo_type,
        file=file,
        actor=current_user,
    )


@router.get("/{repair_id}/photos/{photo_id}")
def get_repair_photo(
    repair_id: UUID,
    photo_id: UUID,
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FileResponse:
    photo, path = PhotoService(db).get_photo_file(repair_id=repair_id, photo_id=photo_id)
    return FileResponse(
        path=path,
        media_type=photo.content_type,
        filename=photo.original_filename,
        headers={"X-Content-Type-Options": "nosniff"},
    )
