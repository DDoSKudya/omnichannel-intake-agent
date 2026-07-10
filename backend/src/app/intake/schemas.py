from dataclasses import dataclass, field
from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, field_validator

from app.intake.types import (
    CollectedSlots,
    IntakeDetails,
    IntakeMetadata,
    SourcePayload,
    empty_collected_slots,
    empty_intake_details,
    empty_intake_metadata,
    empty_source_payload,
    require_intake_details,
    require_source_payload,
)

RequestStatus = Literal["open", "completed"]
Channel = Literal["text", "voice"]
VoiceRole = Literal["bot", "user"]

IntakeDetailsField = Annotated[IntakeDetails, BeforeValidator(require_intake_details)]
SourcePayloadField = Annotated[SourcePayload, BeforeValidator(require_source_payload)]


@dataclass(frozen=True)
class IntakeInput:
    channel: Channel
    raw_text: str
    collected: CollectedSlots = field(default_factory=empty_collected_slots)
    metadata: IntakeMetadata = field(default_factory=empty_intake_metadata)


class IntakeResult(BaseModel):
    channel: Channel
    request_type: str
    summary: str
    details: IntakeDetailsField = Field(default_factory=empty_intake_details)
    needs_human: bool
    analysis_provider: str = "rule_based"
    source_payload: SourcePayloadField = Field(default_factory=empty_source_payload)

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
    attachments: list["IntakeAttachmentRead"] = Field(default_factory=list)


class IntakeAttachmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    original_filename: str
    content_type: str
    size_bytes: int
    is_image: bool
    download_url: str
    created_at: datetime


class IntakePreview(BaseModel):
    channel: Channel
    request_type: str
    summary: str
    details: IntakeDetailsField = Field(default_factory=empty_intake_details)
    needs_human: bool
    analysis_provider: str = "rule_based"


class IntakeRequestListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    channel: Channel
    request_type: str
    summary: str
    details: IntakeDetailsField = Field(default_factory=empty_intake_details)
    needs_human: bool
    status: RequestStatus
    attachment_count: int = 0
    created_at: datetime


class IntakeRequestStatusPatch(BaseModel):
    status: RequestStatus


class IntakeRequestDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    channel: Channel
    request_type: str
    summary: str
    details: IntakeDetailsField
    needs_human: bool
    status: RequestStatus
    analysis_provider: str
    source_payload: SourcePayloadField
    voice_session_id: UUID | None = None
    voice_turns: list[VoiceTurnRead] = Field(default_factory=list)
    attachments: list[IntakeAttachmentRead] = Field(default_factory=list)
    created_at: datetime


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
