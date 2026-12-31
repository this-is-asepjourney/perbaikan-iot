from uuid import UUID

from sqlalchemy.orm import Session

from perbaikan_iot.repositories.activity_log_repo import ActivityLogRepository


def record_activity(
    db: Session,
    *,
    user_id: UUID | None,
    action: str,
    description: str,
    entity_type: str | None = None,
    entity_id: str | None = None,
) -> None:
    repo = ActivityLogRepository(db)
    repo.create(
        user_id=user_id,
        action=action,
        description=description,
        entity_type=entity_type,
        entity_id=entity_id,
    )
