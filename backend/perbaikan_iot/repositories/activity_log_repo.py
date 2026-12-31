from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from perbaikan_iot.models.activity_log import ActivityLog


class ActivityLogRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self,
        *,
        user_id: UUID | None,
        action: str,
        description: str,
        entity_type: str | None = None,
        entity_id: str | None = None,
    ) -> ActivityLog:
        entry = ActivityLog(
            user_id=user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            description=description,
        )
        self.db.add(entry)
        self.db.flush()
        return entry

    def list_logs(
        self,
        *,
        action: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ActivityLog]:
        stmt = select(ActivityLog).options(joinedload(ActivityLog.user))
        if action:
            stmt = stmt.where(ActivityLog.action == action)
        stmt = stmt.order_by(ActivityLog.created_at.desc()).limit(limit).offset(offset)
        return list(self.db.scalars(stmt).all())
