from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from perbaikan_iot.api.deps import get_current_user, require_admin
from perbaikan_iot.core.database import get_db
from perbaikan_iot.models.user import User
from perbaikan_iot.schemas.dashboard import SystemSettingsResponse, SystemSettingsUpdate
from perbaikan_iot.services.settings_service import SettingsService

router = APIRouter(prefix="/settings", tags=["System Settings"])


@router.get("", response_model=SystemSettingsResponse)
def get_settings(
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SystemSettingsResponse:
    return SettingsService(db).get_settings()


@router.patch("", response_model=SystemSettingsResponse)
def update_settings(
    payload: SystemSettingsUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> SystemSettingsResponse:
    return SettingsService(db).update_settings(payload, admin)
