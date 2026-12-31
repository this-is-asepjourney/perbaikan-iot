import csv
import io
from datetime import date
from uuid import UUID

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from sqlalchemy.orm import Session

from perbaikan_iot.repositories.repair_repo import RepairRepository
from perbaikan_iot.schemas.common import PROBLEM_CATEGORY_LABELS, REPAIR_STATUS_LABELS
from perbaikan_iot.schemas.repair import RepairResponse
from perbaikan_iot.services.repair_service import serialize_repair

EXPORT_COLUMNS: list[str] = [
    "Repair ID",
    "MCID",
    "MAC Address",
    "Factory",
    "Line",
    "Repair Date",
    "Problem Category",
    "Problem",
    "Repair Action",
    "Component Replaced",
    "Technician",
    "Status",
]


def _repair_to_row(repair: RepairResponse) -> list[str]:
    return [
        repair.repair_code,
        repair.mcid or "",
        repair.mac_address or "",
        repair.factory_name,
        repair.line_name,
        repair.repair_date.isoformat(),
        PROBLEM_CATEGORY_LABELS.get(repair.problem_category, repair.problem_category),
        repair.problem,
        repair.repair_action,
        repair.component_replaced or "",
        repair.technician_name or repair.technician_username,
        REPAIR_STATUS_LABELS.get(repair.status, repair.status),
    ]


class ReportService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repairs = RepairRepository(db)

    def get_report_rows(
        self,
        *,
        start_date: date | None = None,
        end_date: date | None = None,
        factory_id: UUID | None = None,
        line_id: UUID | None = None,
        status_filter: str | None = None,
        problem_category: str | None = None,
        mcid: str | None = None,
        mac_address: str | None = None,
        include_cancelled: bool = False,
        limit: int = 5000,
    ) -> list[RepairResponse]:
        records = self.repairs.list_filtered(
            start_date=start_date,
            end_date=end_date,
            factory_id=factory_id,
            line_id=line_id,
            status=status_filter,
            problem_category=problem_category,
            mcid=mcid,
            mac_address=mac_address,
            include_cancelled=include_cancelled,
            limit=limit,
            offset=0,
        )
        return [serialize_repair(r) for r in records]

    @staticmethod
    def build_xlsx(repairs: list[RepairResponse]) -> bytes:
        wb = Workbook()
        ws = wb.active
        ws.title = "Repair Report"

        ws.append(EXPORT_COLUMNS)
        header_fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True)
        for col_idx in range(1, len(EXPORT_COLUMNS) + 1):
            cell = ws.cell(row=1, column=col_idx)
            cell.fill = header_fill
            cell.font = header_font

        for repair in repairs:
            ws.append(_repair_to_row(repair))

        ws.freeze_panes = "A2"
        ws.auto_filter.ref = f"A1:{get_column_letter(len(EXPORT_COLUMNS))}{max(len(repairs) + 1, 1)}"

        for col_idx, header in enumerate(EXPORT_COLUMNS, start=1):
            max_len = len(header)
            for row_idx in range(2, len(repairs) + 2):
                val = str(ws.cell(row=row_idx, column=col_idx).value or "")
                if len(val) > max_len:
                    max_len = len(val)
            ws.column_dimensions[get_column_letter(col_idx)].width = min(max_len + 4, 48)

        buffer = io.BytesIO()
        wb.save(buffer)
        return buffer.getvalue()

    @staticmethod
    def build_csv(repairs: list[RepairResponse]) -> bytes:
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(EXPORT_COLUMNS)
        for repair in repairs:
            writer.writerow(_repair_to_row(repair))
        return buffer.getvalue().encode("utf-8-sig")
