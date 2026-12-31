import re
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from perbaikan_iot.schemas.common import DeviceStatusType

_MAC_HEX_RE = re.compile(r"^[0-9A-Fa-f]{12}$")


def normalize_mcid(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip().upper()
    return cleaned if cleaned else None


def normalize_mac(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    hex_only = cleaned.replace(":", "").replace("-", "").replace(".", "").upper()
    if not _MAC_HEX_RE.match(hex_only):
        raise ValueError(
            "Invalid MAC Address format. Expected 12 hex characters (e.g. AA:BB:CC:11:22:33)."
        )
    return ":".join(hex_only[i : i + 2] for i in range(0, 12, 2))


def try_normalize_mac(value: str | None) -> str | None:
    try:
        return normalize_mac(value)
    except ValueError:
        return None


class DeviceCreate(BaseModel):
    mcid: str | None = Field(default=None, max_length=100)
    mac_address: str | None = Field(default=None, max_length=32)
    factory_id: UUID
    line_id: UUID
    status: DeviceStatusType = "active"
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("mcid")
    @classmethod
    def _clean_mcid(cls, v: str | None) -> str | None:
        return normalize_mcid(v)

    @field_validator("mac_address")
    @classmethod
    def _clean_mac(cls, v: str | None) -> str | None:
        return normalize_mac(v)

    @model_validator(mode="after")
    def _require_at_least_one_identifier(self) -> "DeviceCreate":
        if not self.mcid and not self.mac_address:
            raise ValueError("At least one of MCID or MAC Address must be provided.")
        return self


class DeviceUpdate(BaseModel):
    mcid: str | None = Field(default=None, max_length=100)
    mac_address: str | None = Field(default=None, max_length=32)
    factory_id: UUID | None = None
    line_id: UUID | None = None
    status: DeviceStatusType | None = None
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("mcid")
    @classmethod
    def _clean_mcid(cls, v: str | None) -> str | None:
        return normalize_mcid(v)

    @field_validator("mac_address")
    @classmethod
    def _clean_mac(cls, v: str | None) -> str | None:
        return normalize_mac(v)


class DeviceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    mcid: str | None
    mac_address: str | None
    factory_id: UUID
    factory_name: str
    factory_code: str
    line_id: UUID
    line_name: str
    line_code: str
    status: str
    notes: str | None
    repair_count: int = 0
    created_at: datetime
    updated_at: datetime


class DeviceLookupResponse(BaseModel):
    found: bool
    device: DeviceResponse | None = None
    recent_repairs: list[dict] = Field(default_factory=list)
