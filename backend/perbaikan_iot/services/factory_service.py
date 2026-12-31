from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from perbaikan_iot.models.user import User
from perbaikan_iot.repositories.factory_repo import FactoryRepository
from perbaikan_iot.schemas.factory import (
    FactoryCreate,
    FactoryResponse,
    FactoryUpdate,
    LineCreate,
    LineResponse,
    LineUpdate,
)
from perbaikan_iot.services.activity_log_service import record_activity


class FactoryService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = FactoryRepository(db)

    def list_factories(self) -> list[FactoryResponse]:
        rows = self.repo.list_factories()
        return [
            FactoryResponse(
                id=factory.id,
                name=factory.name,
                code=factory.code,
                created_at=factory.created_at,
                line_count=int(line_count),
            )
            for factory, line_count in rows
        ]

    def create_factory(self, payload: FactoryCreate, actor: User) -> FactoryResponse:
        if self.repo.get_factory_by_code(payload.code):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Factory code '{payload.code}' already exists.",
            )
        if self.repo.get_factory_by_name(payload.name):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Factory name '{payload.name}' already exists.",
            )
        factory = self.repo.create_factory(name=payload.name, code=payload.code)
        record_activity(
            self.db,
            user_id=actor.id,
            action="factory_created",
            entity_type="factory",
            entity_id=str(factory.id),
            description=f"Created factory '{factory.name}' ({factory.code}).",
        )
        self.db.commit()
        self.db.refresh(factory)
        return FactoryResponse(
            id=factory.id,
            name=factory.name,
            code=factory.code,
            created_at=factory.created_at,
            line_count=0,
        )

    def update_factory(
        self, factory_id: UUID, payload: FactoryUpdate, actor: User
    ) -> FactoryResponse:
        factory = self.repo.get_factory(factory_id)
        if not factory:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Factory not found.")

        if payload.code is not None and payload.code != factory.code:
            if self.repo.get_factory_by_code(payload.code):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Factory code '{payload.code}' already exists.",
                )
            factory.code = payload.code

        if payload.name is not None and payload.name != factory.name:
            if self.repo.get_factory_by_name(payload.name):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Factory name '{payload.name}' already exists.",
                )
            factory.name = payload.name

        record_activity(
            self.db,
            user_id=actor.id,
            action="factory_updated",
            entity_type="factory",
            entity_id=str(factory.id),
            description=f"Updated factory '{factory.name}' ({factory.code}).",
        )
        self.db.commit()
        self.db.refresh(factory)
        return FactoryResponse(
            id=factory.id,
            name=factory.name,
            code=factory.code,
            created_at=factory.created_at,
            line_count=self.repo.count_lines(factory.id),
        )

    def list_lines(self, factory_id: UUID) -> list[LineResponse]:
        factory = self.repo.get_factory(factory_id)
        if not factory:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Factory not found.")
        return [LineResponse.model_validate(line) for line in self.repo.list_lines(factory_id)]

    def create_line(
        self, factory_id: UUID, payload: LineCreate, actor: User
    ) -> LineResponse:
        factory = self.repo.get_factory(factory_id)
        if not factory:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Factory not found.")
        if self.repo.get_line_by_code(factory_id, payload.code):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Line code '{payload.code}' already exists in factory '{factory.name}'.",
            )
        if self.repo.get_line_by_name(factory_id, payload.name):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Line name '{payload.name}' already exists in factory '{factory.name}'.",
            )
        line = self.repo.create_line(factory_id=factory_id, name=payload.name, code=payload.code)
        record_activity(
            self.db,
            user_id=actor.id,
            action="line_created",
            entity_type="line",
            entity_id=str(line.id),
            description=f"Created line '{line.name}' ({line.code}) in factory '{factory.name}'.",
        )
        self.db.commit()
        self.db.refresh(line)
        return LineResponse.model_validate(line)

    def update_line(
        self, factory_id: UUID, line_id: UUID, payload: LineUpdate, actor: User
    ) -> LineResponse:
        line = self.repo.get_line(line_id)
        if not line or line.factory_id != factory_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Line not found in the specified factory.",
            )

        if payload.code is not None and payload.code != line.code:
            if self.repo.get_line_by_code(factory_id, payload.code):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Line code '{payload.code}' already exists in this factory.",
                )
            line.code = payload.code

        if payload.name is not None and payload.name != line.name:
            if self.repo.get_line_by_name(factory_id, payload.name):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Line name '{payload.name}' already exists in this factory.",
                )
            line.name = payload.name

        record_activity(
            self.db,
            user_id=actor.id,
            action="line_updated",
            entity_type="line",
            entity_id=str(line.id),
            description=f"Updated line '{line.name}' ({line.code}).",
        )
        self.db.commit()
        self.db.refresh(line)
        return LineResponse.model_validate(line)
