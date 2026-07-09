from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

Channel = Literal["text", "voice"]
VoiceRole = Literal["bot", "user"]


def _require_object_dict(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        msg = "must be a JSON object"
        raise ValueError(msg)
    return value


@dataclass(frozen=True)
class IntakeInput:
    channel: Channel
    raw_text: str
    collected: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)


class IntakeResult(BaseModel):
    channel: Channel
    request_type: str
    summary: str
    details: dict[str, Any] = Field(default_factory=dict)
    needs_human: bool
    analysis_provider: str = "rule_based"
    source_payload: dict[str, Any] = Field(default_factory=dict)

    @field_validator("details", "source_payload")
    @classmethod
    def validate_object_fields(cls, value: Any) -> dict[str, Any]:
        return _require_object_dict(value)

    @field_validator("summary")
    @classmethod
    def validate_summary(cls, value: str) -> str:
        if not value.strip():
            msg = "summary must not be empty"
            raise ValueError(msg)
        return value


class VoiceTurnRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    role: VoiceRole
    message: str
    created_at: datetime
    step_key: str | None = None


class IntakeRequestListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    channel: Channel
    request_type: str
    summary: str
    needs_human: bool
    created_at: datetime


class IntakeRequestDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    channel: Channel
    request_type: str
    summary: str
    details: dict[str, Any]
    needs_human: bool
    analysis_provider: str
    source_payload: dict[str, Any]
    voice_session_id: UUID | None = None
    voice_turns: list[VoiceTurnRead] = Field(default_factory=list)
    created_at: datetime

    @field_validator("details", "source_payload")
    @classmethod
    def validate_object_fields(cls, value: Any) -> dict[str, Any]:
        return _require_object_dict(value)


class TextIntakeCreate(BaseModel):
    text: str = Field(min_length=1, max_length=10_000)

    @field_validator("text")
    @classmethod
    def validate_text(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            msg = "text must not be empty"
            raise ValueError(msg)
        return stripped
