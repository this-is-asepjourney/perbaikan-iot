from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

PlanPriority = Literal["high", "medium", "low"]
PlanStatus = Literal["planned", "in_progress", "done", "skipped"]


class RepairPlanCreate(BaseModel):
    plan_date: date | None = None
    device_serial: str = Field(min_length=1, max_length=100)
    device_id: UUID | None = None
    ticket_id: int | None = None
    priority: PlanPriority = "medium"
    assigned_to: str = Field(default="", max_length=80)
    notes: str = Field(default="", max_length=1000)


class RepairPlanUpdate(BaseModel):
    priority: PlanPriority | None = None
    status: PlanStatus | None = None
    assigned_to: str | None = Field(default=None, max_length=80)
    notes: str | None = Field(default=None, max_length=1000)


class RepairPlanResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    plan_date: date
    device_serial: str
    device_id: UUID | None = None
    ticket_id: int | None = None
    priority: str
    status: str
    assigned_to: str
    notes: str
    created_by: str
    created_at: datetime
    updated_at: datetime
    device_status: str | None = None
    factory_name: str | None = None
    line_name: str | None = None
