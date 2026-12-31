from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from perbaikan_iot.core.security import create_access_token, verify_password
from perbaikan_iot.repositories.user_repo import UserRepository
from perbaikan_iot.schemas.auth import TokenResponse, UserResponse
from perbaikan_iot.services.activity_log_service import record_activity


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserRepository(db)

    def authenticate(self, username: str, password: str) -> TokenResponse:
        user = self.users.get_by_username(username.strip())
        if not user or not verify_password(password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password.",
            )
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is inactive.",
            )
        token = create_access_token(user_id=user.id, username=user.username, role=user.role)
        record_activity(
            self.db,
            user_id=user.id,
            action="user_login",
            entity_type="user",
            entity_id=str(user.id),
            description=f"User '{user.username}' logged in.",
        )
        self.db.commit()
        return TokenResponse(
            access_token=token,
            user=UserResponse.model_validate(user),
        )
