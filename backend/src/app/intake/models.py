from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.models import Base
from app.intake.types import IntakeDetails, SourcePayload

if TYPE_CHECKING:
    from app.ai_chat.models import VoiceSession
    from app.intake.attachment_models import IntakeAttachment


class IntakeRequest(Base):
    __tablename__ = "intake_requests"
    __table_args__ = (
        Index("ix_intake_requests_created_at", "created_at"),
        Index("ix_intake_requests_channel", "channel"),
        Index("ix_intake_requests_needs_human", "needs_human"),
        Index("ix_intake_requests_request_type", "request_type"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    channel: Mapped[str] = mapped_column(String(16), nullable=False)
    request_type: Mapped[str] = mapped_column(String(64), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    details: Mapped[IntakeDetails] = mapped_column(JSONB, nullable=False, insert_default=dict)
    needs_human: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    source_payload: Mapped[SourcePayload] = mapped_column(
        JSONB, nullable=False, insert_default=dict
    )
    analysis_provider: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="open", server_default="open"
    )
    voice_session_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("voice_sessions.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    voice_session: Mapped[VoiceSession | None] = relationship(
        "VoiceSession",
        foreign_keys=[voice_session_id],
        uselist=False,
    )
    attachments: Mapped[list[IntakeAttachment]] = relationship(
        "IntakeAttachment",
        back_populates="intake_request",
        order_by="IntakeAttachment.created_at",
        cascade="all, delete-orphan",
    )
