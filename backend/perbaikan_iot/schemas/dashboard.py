from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from perbaikan_iot.schemas.repair import RepairResponse


class FactoryRepairCount(BaseModel):
    factory_id: UUID
    factory_name: str
    factory_code: str
    repair_count: int


class LineRepairCount(BaseModel):
    factory_id: UUID
    factory_name: str
    line_id: UUID
    line_name: str
    line_code: str
    repair_count: int


class DailyTrendPoint(BaseModel):
    date: str
    incoming_repairs: int
    completed_repairs: int
    net_change: int


class DashboardSummary(BaseModel):
    total_devices: int
    total_repairs: int
    completed_repairs: int
    pending_repairs: int
    in_progress_repairs: int
    failed_repairs: int
    need_replacement_repairs: int
    repairs_by_factory: list[FactoryRepairCount]
    repairs_by_line: list[LineRepairCount]
    daily_trends: list[DailyTrendPoint]
    recent_repairs: list[RepairResponse]


class ActivityLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID | None
    username: str | None
    action: str
    entity_type: str | None
    entity_id: str | None
    description: str
    created_at: datetime


class SystemSettingsResponse(BaseModel):
    allow_technician_device_registration: bool
    require_photo_before: bool
    allow_technician_edit_any_repair: bool


class SystemSettingsUpdate(BaseModel):
    allow_technician_device_registration: bool | None = None
    require_photo_before: bool | None = None
    allow_technician_edit_any_repair: bool | None = None
