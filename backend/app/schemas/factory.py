from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class FactoryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    code: str = Field(..., min_length=1, max_length=50)

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        val = v.strip()
        if not val:
            raise ValueError("Name cannot be empty.")
        return val

    @field_validator("code")
    @classmethod
    def normalize_code(cls, v: str) -> str:
        val = v.strip().upper()
        if not val:
            raise ValueError("Code cannot be empty.")
        return val


class FactoryUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    code: str | None = Field(default=None, min_length=1, max_length=50)

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str | None) -> str | None:
        if v is None:
            return None
        val = v.strip()
        if not val:
            raise ValueError("Name cannot be empty.")
        return val

    @field_validator("code")
    @classmethod
    def normalize_code(cls, v: str | None) -> str | None:
        if v is None:
            return None
        val = v.strip().upper()
        if not val:
            raise ValueError("Code cannot be empty.")
        return val


class LineCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    code: str = Field(..., min_length=1, max_length=50)

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        val = v.strip()
        if not val:
            raise ValueError("Name cannot be empty.")
        return val

    @field_validator("code")
    @classmethod
    def normalize_code(cls, v: str) -> str:
        val = v.strip().upper()
        if not val:
            raise ValueError("Code cannot be empty.")
        return val


class LineUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    code: str | None = Field(default=None, min_length=1, max_length=50)

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str | None) -> str | None:
        if v is None:
            return None
        val = v.strip()
        if not val:
            raise ValueError("Name cannot be empty.")
        return val

    @field_validator("code")
    @classmethod
    def normalize_code(cls, v: str | None) -> str | None:
        if v is None:
            return None
        val = v.strip().upper()
        if not val:
            raise ValueError("Code cannot be empty.")
        return val


class LineResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    factory_id: UUID
    name: str
    code: str
    created_at: datetime


class FactoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    code: str
    created_at: datetime
    line_count: int = 0
