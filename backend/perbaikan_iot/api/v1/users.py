from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from perbaikan_iot.api.deps import require_admin
from perbaikan_iot.core.database import get_db
from perbaikan_iot.models.user import User
from perbaikan_iot.schemas.auth import UserCreate, UserResponse, UserUpdate
from perbaikan_iot.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("", response_model=list[UserResponse])
def list_users(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[UserResponse]:
    return UserService(db).list_users()


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> UserResponse:
    return UserService(db).create_user(payload, admin)


@router.patch("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: UUID,
    payload: UserUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> UserResponse:
    return UserService(db).update_user(user_id, payload, admin)
