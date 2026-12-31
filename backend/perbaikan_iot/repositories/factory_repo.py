from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from perbaikan_iot.models.factory import Factory, Line


class FactoryRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_factories(self) -> list[tuple[Factory, int]]:
        stmt = (
            select(Factory, func.count(Line.id))
            .outerjoin(Line, Line.factory_id == Factory.id)
            .group_by(Factory.id)
            .order_by(Factory.name.asc())
        )
        return list(self.db.execute(stmt).all())

    def get_factory(self, factory_id: UUID) -> Factory | None:
        return self.db.get(Factory, factory_id)

    def get_factory_by_code(self, code: str) -> Factory | None:
        return self.db.scalar(select(Factory).where(Factory.code == code))

    def get_factory_by_name(self, name: str) -> Factory | None:
        return self.db.scalar(select(Factory).where(Factory.name == name))

    def create_factory(self, name: str, code: str) -> Factory:
        factory = Factory(name=name, code=code)
        self.db.add(factory)
        self.db.flush()
        return factory

    def list_lines(self, factory_id: UUID) -> list[Line]:
        stmt = select(Line).where(Line.factory_id == factory_id).order_by(Line.name.asc())
        return list(self.db.scalars(stmt).all())

    def get_line(self, line_id: UUID) -> Line | None:
        return self.db.get(Line, line_id)

    def get_line_by_code(self, factory_id: UUID, code: str) -> Line | None:
        return self.db.scalar(
            select(Line).where(Line.factory_id == factory_id, Line.code == code)
        )

    def get_line_by_name(self, factory_id: UUID, name: str) -> Line | None:
        return self.db.scalar(
            select(Line).where(Line.factory_id == factory_id, Line.name == name)
        )

    def create_line(self, factory_id: UUID, name: str, code: str) -> Line:
        line = Line(factory_id=factory_id, name=name, code=code)
        self.db.add(line)
        self.db.flush()
        return line

    def count_lines(self, factory_id: UUID) -> int:
        return int(
            self.db.scalar(select(func.count(Line.id)).where(Line.factory_id == factory_id)) or 0
        )
