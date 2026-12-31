from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from perbaikan_iot.core.security import hash_password
from perbaikan_iot.models.user import User
from perbaikan_iot.repositories.user_repo import UserRepository
from perbaikan_iot.schemas.auth import UserCreate, UserResponse, UserUpdate
from perbaikan_iot.services.activity_log_service import record_activity


class UserService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = UserRepository(db)

    def list_users(self) -> list[UserResponse]:
        return [UserResponse.model_validate(u) for u in self.repo.list_users()]

    def create_user(self, payload: UserCreate, actor: User) -> UserResponse:
        if self.repo.get_by_username(payload.username):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Username '{payload.username}' already exists.",
            )
        user = self.repo.create(
            username=payload.username,
            full_name=payload.full_name.strip() if payload.full_name else None,
            password_hash=hash_password(payload.password),
            role=payload.role,
            is_active=payload.is_active,
        )
        record_activity(
            self.db,
            user_id=actor.id,
            action="user_created",
            entity_type="user",
            entity_id=str(user.id),
            description=f"Created user '{user.username}' with role '{user.role}'.",
        )
        self.db.commit()
        self.db.refresh(user)
        return UserResponse.model_validate(user)

    def update_user(self, user_id: UUID, payload: UserUpdate, actor: User) -> UserResponse:
        user = self.repo.get_by_id(user_id)
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

        if payload.is_active is False and user.id == actor.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You cannot deactivate your own account.",
            )

        changes: list[str] = []
        if "full_name" in payload.model_fields_set:
            user.full_name = payload.full_name.strip() if payload.full_name else None
            changes.append("full_name")
        if payload.role is not None and payload.role != user.role:
            changes.append(f"role: {user.role} -> {payload.role}")
            user.role = payload.role
        if payload.is_active is not None and payload.is_active != user.is_active:
            changes.append(f"is_active: {user.is_active} -> {payload.is_active}")
            user.is_active = payload.is_active
        if payload.password is not None:
            user.password_hash = hash_password(payload.password)
            changes.append("password_reset")

        record_activity(
            self.db,
            user_id=actor.id,
            action="user_updated",
            entity_type="user",
            entity_id=str(user.id),
            description=f"Updated user '{user.username}': {', '.join(changes) or 'no changes'}.",
        )
        self.db.commit()
        self.db.refresh(user)
        return UserResponse.model_validate(user)
