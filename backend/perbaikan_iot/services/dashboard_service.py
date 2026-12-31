from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from perbaikan_iot.models.device import Device
from perbaikan_iot.models.factory import Factory, Line
from perbaikan_iot.models.repair import Repair
from perbaikan_iot.repositories.repair_repo import RepairRepository
from perbaikan_iot.schemas.dashboard import (
    DailyTrendPoint,
    DashboardSummary,
    FactoryRepairCount,
    LineRepairCount,
)
from perbaikan_iot.services.repair_service import serialize_repair

JAKARTA_TZ = timezone(timedelta(hours=7))


class DashboardService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repairs = RepairRepository(db)

    def get_summary(self) -> DashboardSummary:
        total_devices = int(self.db.scalar(select(func.count(Device.id))) or 0)

        status_rows = self.db.execute(
            select(Repair.status, func.count(Repair.id))
            .where(Repair.is_cancelled.is_(False))
            .group_by(Repair.status)
        ).all()
        counts = {row[0]: int(row[1]) for row in status_rows}
        total_repairs = sum(counts.values())

        factory_rows = self.db.execute(
            select(Factory.id, Factory.name, Factory.code, func.count(Repair.id))
            .outerjoin(
                Repair,
                (Repair.factory_id == Factory.id) & (Repair.is_cancelled.is_(False)),
            )
            .group_by(Factory.id, Factory.name, Factory.code)
            .order_by(func.count(Repair.id).desc(), Factory.name.asc())
        ).all()
        repairs_by_factory = [
            FactoryRepairCount(
                factory_id=row[0],
                factory_name=row[1],
                factory_code=row[2],
                repair_count=int(row[3]),
            )
            for row in factory_rows
        ]

        line_rows = self.db.execute(
            select(
                Factory.id,
                Factory.name,
                Line.id,
                Line.name,
                Line.code,
                func.count(Repair.id),
            )
            .join(Factory, Line.factory_id == Factory.id)
            .outerjoin(
                Repair,
                (Repair.line_id == Line.id) & (Repair.is_cancelled.is_(False)),
            )
            .group_by(Factory.id, Factory.name, Line.id, Line.name, Line.code)
            .order_by(func.count(Repair.id).desc(), Factory.name.asc(), Line.name.asc())
        ).all()
        repairs_by_line = [
            LineRepairCount(
                factory_id=row[0],
                factory_name=row[1],
                line_id=row[2],
                line_name=row[3],
                line_code=row[4],
                repair_count=int(row[5]),
            )
            for row in line_rows
        ]

        recent = self.repairs.list_filtered(include_cancelled=False, limit=10, offset=0)

        today = datetime.now(JAKARTA_TZ).date()
        start_date = today - timedelta(days=13)
        trend_rows = self.db.execute(
            select(Repair.repair_date, Repair.status, func.count(Repair.id))
            .where(
                Repair.is_cancelled.is_(False),
                Repair.repair_date >= start_date,
                Repair.repair_date <= today,
            )
            .group_by(Repair.repair_date, Repair.status)
        ).all()

        incoming_by_day: dict[str, int] = {}
        completed_by_day: dict[str, int] = {}
        for r_date, r_status, r_count in trend_rows:
            day_key = r_date.isoformat()
            cnt = int(r_count)
            incoming_by_day[day_key] = incoming_by_day.get(day_key, 0) + cnt
            if r_status == "completed":
                completed_by_day[day_key] = completed_by_day.get(day_key, 0) + cnt

        daily_trends: list[DailyTrendPoint] = []
        for offset in range(14):
            d = (start_date + timedelta(days=offset)).isoformat()
            inc = incoming_by_day.get(d, 0)
            comp = completed_by_day.get(d, 0)
            daily_trends.append(
                DailyTrendPoint(
                    date=d,
                    incoming_repairs=inc,
                    completed_repairs=comp,
                    net_change=inc - comp,
                )
            )

        return DashboardSummary(
            total_devices=total_devices,
            total_repairs=total_repairs,
            completed_repairs=counts.get("completed", 0),
            pending_repairs=counts.get("pending", 0),
            in_progress_repairs=counts.get("in_progress", 0),
            failed_repairs=counts.get("failed", 0),
            need_replacement_repairs=counts.get("need_replacement", 0),
            repairs_by_factory=repairs_by_factory,
            repairs_by_line=repairs_by_line,
            daily_trends=daily_trends,
            recent_repairs=[serialize_repair(r) for r in recent],
        )
