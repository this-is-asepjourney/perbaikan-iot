from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from perbaikan_iot.api.deps import require_admin
from perbaikan_iot.core.database import get_db
from perbaikan_iot.models.user import User
from perbaikan_iot.repositories.activity_log_repo import ActivityLogRepository
from perbaikan_iot.schemas.dashboard import ActivityLogResponse

router = APIRouter(prefix="/activity-logs", tags=["Activity Logs"])


@router.get("", response_model=list[ActivityLogResponse])
def list_activity_logs(
    action: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[ActivityLogResponse]:
    entries = ActivityLogRepository(db).list_logs(action=action, limit=limit, offset=offset)
    return [
        ActivityLogResponse(
            id=entry.id,
            user_id=entry.user_id,
            username=entry.user.username if entry.user else None,
            action=entry.action,
            entity_type=entry.entity_type,
            entity_id=entry.entity_id,
            description=entry.description,
            created_at=entry.created_at,
        )
        for entry in entries
    ]
