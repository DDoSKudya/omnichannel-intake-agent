from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from app.ai_chat.steps import DialogueStep
from app.intake.schemas import (
    IntakeAttachmentRead,
    IntakePreview,
    IntakeRequestDetail,
    VoiceTurnRead,
)
from app.intake.types import CollectedSlots


class VoiceSessionListItem(BaseModel):
    session_id: UUID
    status: str
    title: str
    created_at: datetime
    updated_at: datetime


class VoiceSessionCreateResponse(BaseModel):
    session_id: UUID
    status: Literal["active"]
    bot_message: str
    step: DialogueStep


class VoiceReplyCreate(BaseModel):
    message: str = Field(min_length=1, max_length=10_000)

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            msg = "message must not be empty"
            raise ValueError(msg)
        return stripped


class VoiceSessionReplyResponse(BaseModel):
    session_id: UUID
    status: Literal["active", "pending_confirm", "completed"]
    done: bool
    user_message: str | None = None
    bot_message: str | None = None
    step: DialogueStep | None = None
    intake_preview: IntakePreview | None = None
    intake_request: IntakeRequestDetail | None = None
    user_attachments: list[IntakeAttachmentRead] = Field(default_factory=list)


class VoiceSessionConfirmResponse(BaseModel):
    session_id: UUID
    status: Literal["completed"]
    intake_request: IntakeRequestDetail


class VoiceSessionDetail(BaseModel):
    session_id: UUID
    status: str
    current_step: str
    collected_data: CollectedSlots
    intake_request_id: UUID | None
    intake_preview: IntakePreview | None = None
    turns: list[VoiceTurnRead]
    created_at: datetime
    completed_at: datetime | None
