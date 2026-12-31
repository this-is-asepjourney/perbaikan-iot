from datetime import date, datetime, timezone
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from perbaikan_iot.api.deps import get_current_user
from perbaikan_iot.core.database import get_db
from perbaikan_iot.models.user import User
from perbaikan_iot.schemas.repair import RepairResponse
from perbaikan_iot.services.report_service import ReportService

router = APIRouter(prefix="/reports", tags=["Reports & Exports"])


@router.get("/repairs", response_model=list[RepairResponse])
def get_report_repairs(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    factory_id: UUID | None = Query(default=None),
    line_id: UUID | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    problem_category: str | None = Query(default=None),
    mcid: str | None = Query(default=None),
    mac_address: str | None = Query(default=None),
    include_cancelled: bool = Query(default=False),
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[RepairResponse]:
    return ReportService(db).get_report_rows(
        start_date=start_date,
        end_date=end_date,
        factory_id=factory_id,
        line_id=line_id,
        status_filter=status_filter,
        problem_category=problem_category,
        mcid=mcid,
        mac_address=mac_address,
        include_cancelled=include_cancelled,
    )


@router.get("/export")
def export_repairs(
    export_format: Literal["xlsx", "csv"] = Query(default="xlsx", alias="format"),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    factory_id: UUID | None = Query(default=None),
    line_id: UUID | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    problem_category: str | None = Query(default=None),
    mcid: str | None = Query(default=None),
    mac_address: str | None = Query(default=None),
    include_cancelled: bool = Query(default=False),
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    svc = ReportService(db)
    rows = svc.get_report_rows(
        start_date=start_date,
        end_date=end_date,
        factory_id=factory_id,
        line_id=line_id,
        status_filter=status_filter,
        problem_category=problem_category,
        mcid=mcid,
        mac_address=mac_address,
        include_cancelled=include_cancelled,
    )
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    if export_format == "csv":
        data = svc.build_csv(rows)
        return Response(
            content=data,
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="iot_repairs_{stamp}.csv"',
            },
        )
    data = svc.build_xlsx(rows)
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f'attachment; filename="iot_repairs_{stamp}.xlsx"',
        },
    )
