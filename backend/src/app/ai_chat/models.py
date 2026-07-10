import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.models import Base
from app.intake.types import CollectedSlots


class VoiceSession(Base):
    __tablename__ = "voice_sessions"
    __table_args__ = (Index("ix_voice_sessions_status_created_at", "status", "created_at"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    current_step: Mapped[str] = mapped_column(String(64), nullable=False)
    collected_data: Mapped[CollectedSlots] = mapped_column(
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
    client_key: Mapped[str | None] = mapped_column(String(64), nullable=True)

    intake_request = relationship(
        "IntakeRequest",
        foreign_keys=[intake_request_id],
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
    attachments: Mapped[list["VoiceTurnAttachment"]] = relationship(
        "VoiceTurnAttachment",
        back_populates="turn",
        order_by="VoiceTurnAttachment.created_at",
        cascade="all, delete-orphan",
    )


class VoiceTurnAttachment(Base):
    __tablename__ = "voice_turn_attachments"
    __table_args__ = (
        Index("ix_voice_turn_attachments_turn_created_at", "voice_turn_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    voice_turn_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("voice_turns.id", ondelete="CASCADE"),
        nullable=False,
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(128), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    turn: Mapped[VoiceTurn] = relationship("VoiceTurn", back_populates="attachments")
