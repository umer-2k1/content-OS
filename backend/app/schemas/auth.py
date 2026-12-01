"""Pydantic schemas for auth. Shapes, validation and docs in one place."""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class PinRequest(BaseModel):
    pin: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")

    @field_validator("pin")
    @classmethod
    def _digits_only(cls, value: str) -> str:
        if not value.isdigit():
            raise ValueError("PIN must be digits only")
        return value


class ChangePinRequest(BaseModel):
    pin: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")
    new_pin: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")


class SessionInfo(BaseModel):
    id: uuid.UUID
    device_label: str | None = None
    ip_address: str | None = None
    created_at: datetime
    last_seen_at: datetime | None = None
    expires_at: datetime
    is_current: bool = False

    model_config = {"from_attributes": True}


class UserInfo(BaseModel):
    id: uuid.UUID
    email: str | None = None
    display_name: str | None = None
    timezone: str

    model_config = {"from_attributes": True}


class MeResponse(BaseModel):
    user: UserInfo
    sessions: list[SessionInfo]
