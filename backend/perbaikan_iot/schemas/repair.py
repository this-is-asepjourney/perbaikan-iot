from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from perbaikan_iot.schemas.common import ActiveRepairStatusType, ProblemCategoryType
from perbaikan_iot.schemas.device import normalize_mac, normalize_mcid


class RepairPhotoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    repair_id: UUID
    photo_type: str
    original_filename: str
    content_type: str
    file_size: int
    storage_backend: str = "local"
    minio_bucket: str | None = None
    object_key: str | None = None
    external_url: str | None = None
    download_url: str
    created_at: datetime


class RepairCreate(BaseModel):
    device_id: UUID | None = None
    mcid: str | None = Field(default=None, max_length=100)
    mac_address: str | None = Field(default=None, max_length=32)
    factory_id: UUID
    line_id: UUID
    update_device_location: bool = False
    repair_date: date = Field(default_factory=date.today)
    problem_category: ProblemCategoryType
    problem: str = Field(..., min_length=1, max_length=4000)
    repair_action: str = Field(default="", max_length=4000)
    component_replaced: str | None = Field(default=None, max_length=255)
    status: ActiveRepairStatusType = "pending"

    @field_validator("mcid")
    @classmethod
    def _clean_mcid(cls, v: str | None) -> str | None:
        return normalize_mcid(v)

    @field_validator("mac_address")
    @classmethod
    def _clean_mac(cls, v: str | None) -> str | None:
        return normalize_mac(v)

    @field_validator("problem")
    @classmethod
    def _clean_problem(cls, v: str) -> str:
        val = v.strip()
        if not val:
            raise ValueError("Problem description is required.")
        return val

    @field_validator("repair_action")
    @classmethod
    def _clean_action(cls, v: str) -> str:
        return v.strip()

    @field_validator("component_replaced")
    @classmethod
    def _clean_component(cls, v: str | None) -> str | None:
        if v is None:
            return None
        val = v.strip()
        return val if val else None

    @model_validator(mode="after")
    def _validate_target_and_completion(self) -> "RepairCreate":
        if not self.device_id and not self.mcid and not self.mac_address:
            raise ValueError("Provide device_id, mcid, or mac_address to identify the device.")
        if self.status == "completed" and not self.repair_action:
            raise ValueError("Repair action is required when marking a repair as completed.")
        return self


class RepairUpdate(BaseModel):
    factory_id: UUID | None = None
    line_id: UUID | None = None
    repair_date: date | None = None
    problem_category: ProblemCategoryType | None = None
    problem: str | None = Field(default=None, min_length=1, max_length=4000)
    repair_action: str | None = Field(default=None, max_length=4000)
    component_replaced: str | None = Field(default=None, max_length=255)
    status: ActiveRepairStatusType | None = None

    @field_validator("problem")
    @classmethod
    def _clean_problem(cls, v: str | None) -> str | None:
        if v is None:
            return None
        val = v.strip()
        if not val:
            raise ValueError("Problem description cannot be empty.")
        return val

    @field_validator("repair_action")
    @classmethod
    def _clean_action(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return v.strip()

    @field_validator("component_replaced")
    @classmethod
    def _clean_component(cls, v: str | None) -> str | None:
        if v is None:
            return None
        val = v.strip()
        return val if val else None


class RepairCancelRequest(BaseModel):
    reason: str = Field(..., min_length=3, max_length=1000)

    @field_validator("reason")
    @classmethod
    def _clean_reason(cls, v: str) -> str:
        val = v.strip()
        if len(val) < 3:
            raise ValueError("Cancellation reason must be at least 3 characters.")
        return val


class RepairResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    repair_code: str
    device_id: UUID
    mcid: str | None
    mac_address: str | None
    factory_id: UUID
    factory_name: str
    factory_code: str
    line_id: UUID
    line_name: str
    line_code: str
    technician_id: UUID
    technician_username: str
    technician_name: str | None
    repair_date: date
    problem_category: str
    problem: str
    repair_action: str
    component_replaced: str | None
    status: str
    is_cancelled: bool
    cancelled_reason: str | None
    photos: list[RepairPhotoResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
