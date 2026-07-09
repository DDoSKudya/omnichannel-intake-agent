import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.models import Base

if TYPE_CHECKING:
    from app.intake.models import IntakeRequest


class VoiceSession(Base):
    __tablename__ = "voice_sessions"
    __table_args__ = (Index("ix_voice_sessions_status_created_at", "status", "created_at"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    current_step: Mapped[str] = mapped_column(String(64), nullable=False)
    collected_data: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, insert_default=dict
    )
    intake_request_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("intake_requests.id", ondelete="SET NULL"),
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
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    intake_request: Mapped["IntakeRequest | None"] = relationship(
        "IntakeRequest",
        foreign_keys=[intake_request_id],
        back_populates="voice_session",
        uselist=False,
    )
    turns: Mapped[list["VoiceTurn"]] = relationship(
        "VoiceTurn",
        back_populates="session",
        order_by="VoiceTurn.created_at",
        cascade="all, delete-orphan",
    )


class VoiceTurn(Base):
    __tablename__ = "voice_turns"
    __table_args__ = (Index("ix_voice_turns_session_created_at", "session_id", "created_at"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("voice_sessions.id", ondelete="CASCADE"),
        nullable=False,
    )
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    step_key: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    session: Mapped[VoiceSession] = relationship("VoiceSession", back_populates="turns")
