from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

TicketSourceGroup = Literal["eternal", "pt", "sysctrl", "manual", "aaron"]
TicketSeverity = Literal["low", "medium", "high", "critical"]
TicketStatus = Literal["open", "in_progress", "waiting_part", "resolved", "closed"]
TicketActionType = Literal["created", "status_change", "note", "part_replaced", "photo_added"]
MaintenanceStatus = Literal["scheduled", "due", "overdue", "paused"]


class AaronWebhookPayload(BaseModel):
    model_config = ConfigDict(extra="allow")

    device_id: str | None = None
    MCID: str | None = None
    device_serial: str | None = None
    rule_name: str | None = None
    title: str | None = None
    message: str | None = None
    source_group: str | None = "eternal"
    severity: TicketSeverity | None = "high"
    metadata: dict[str, Any] = Field(default_factory=dict)


class AaronWebhookResponse(BaseModel):
    ok: bool = True
    deduplicated: bool = False
    ticket_code: str
    ticket_id: int
    device_serial: str


class TicketLogCreate(BaseModel):
    action_type: TicketActionType = "note"
    message: str = Field(..., min_length=1, max_length=2000)


class TicketLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_id: int
    actor: str
    action_type: str
    old_status: str
    new_status: str
    message: str
    created_at: datetime


class TicketCreate(BaseModel):
    device_serial: str = Field(..., min_length=1, max_length=64)
    source_group: TicketSourceGroup = "manual"
    source_rule: str = Field(default="", max_length=120)
    severity: TicketSeverity = "medium"
    title: str = Field(..., min_length=1, max_length=180)
    description: str = Field(default="", max_length=4000)
    assigned_to: str = Field(default="", max_length=80)
    linked_repair_id: UUID | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class TicketUpdate(BaseModel):
    severity: TicketSeverity | None = None
    status: TicketStatus | None = None
    title: str | None = Field(default=None, min_length=1, max_length=180)
    description: str | None = Field(default=None, max_length=4000)
    diagnosis: str | None = Field(default=None, max_length=4000)
    resolution: str | None = Field(default=None, max_length=4000)
    assigned_to: str | None = Field(default=None, max_length=80)
    linked_repair_id: UUID | None = None


class TicketResponse(BaseModel):
    id: int
    ticket_code: str
    device_serial: str
    device_id: UUID | None
    linked_repair_id: UUID | None
    source_group: str
    source_rule: str
    severity: str
    status: str
    title: str
    description: str
    diagnosis: str
    resolution: str
    assigned_to: str
    reported_by: str
    evidence_urls: list[Any] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    opened_at: datetime
    resolved_at: datetime | None
    updated_at: datetime
    logs: list[TicketLogResponse] = Field(default_factory=list)


class MaintenanceCreate(BaseModel):
    device_serial: str = Field(..., min_length=1, max_length=64)
    task_name: str = Field(..., min_length=1, max_length=140)
    interval_days: int = Field(default=30, ge=1, le=3650)
    next_due_at: datetime
    assigned_to: str = Field(default="", max_length=80)
    notes: str = Field(default="", max_length=2000)


class MaintenanceUpdate(BaseModel):
    task_name: str | None = Field(default=None, min_length=1, max_length=140)
    interval_days: int | None = Field(default=None, ge=1, le=3650)
    next_due_at: datetime | None = None
    assigned_to: str | None = Field(default=None, max_length=80)
    status: MaintenanceStatus | None = None
    notes: str | None = Field(default=None, max_length=2000)


class MaintenanceCompleteRequest(BaseModel):
    notes: str = Field(default="", max_length=2000)


class MaintenanceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    device_serial: str
    task_name: str
    interval_days: int
    last_done_at: datetime | None
    next_due_at: datetime
    assigned_to: str
    status: str
    effective_status: str
    notes: str
    created_at: datetime
    updated_at: datetime


class AaronStatusResponse(BaseModel):
    configured: bool
    reachable: bool
    base_url: str
    mqtt_prefix: str
    minio_bucket: str
    photo_storage_mode: str
    webhook_secret_enabled: bool
    server_pulse: dict[str, Any] | None = None
    error: str | None = None


class AaronLiveDevicesResponse(BaseModel):
    eternal: Any = None
    pt_industrial: Any = None
    errors: list[str] = Field(default_factory=list)


class AaronMqttTestRequest(BaseModel):
    device_serial: str = Field(default="ETL-ESP32-001", min_length=1, max_length=64)
    event: str = Field(default="integration_check", min_length=1, max_length=64)
    message: str = Field(default="Integration test from perbaikan-iot", max_length=500)


class AaronBackupResponse(BaseModel):
    ok: bool
    database_name: str
    engine: str
    result: dict[str, Any] = Field(default_factory=dict)
