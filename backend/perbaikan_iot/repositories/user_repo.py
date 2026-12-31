from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from perbaikan_iot.models.user import User


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, user_id: UUID) -> User | None:
        return self.db.get(User, user_id)

    def get_by_username(self, username: str) -> User | None:
        return self.db.scalar(select(User).where(User.username == username))

    def list_users(self) -> list[User]:
        return list(self.db.scalars(select(User).order_by(User.username.asc())).all())

    def count_users(self) -> int:
        return int(self.db.scalar(select(func.count(User.id))) or 0)

    def create(
        self,
        *,
        username: str,
        full_name: str | None,
        password_hash: str,
        role: str,
        is_active: bool = True,
    ) -> User:
        user = User(
            username=username,
            full_name=full_name,
            password_hash=password_hash,
            role=role,
            is_active=is_active,
        )
        self.db.add(user)
        self.db.flush()
        return user
