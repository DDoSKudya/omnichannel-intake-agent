import uuid

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.db import get_session
from app.voice_channel.models import VoiceSession, VoiceTurn


def save_voice_session(row: VoiceSession) -> VoiceSession:
    session = get_session()
    session.add(row)
    session.flush()
    return row


def get_voice_session(session_id: uuid.UUID) -> VoiceSession | None:
    return get_session().scalar(select(VoiceSession).where(VoiceSession.id == session_id))


def get_voice_session_with_turns(session_id: uuid.UUID) -> VoiceSession | None:
    return get_session().scalar(
        select(VoiceSession)
        .options(selectinload(VoiceSession.turns))
        .where(VoiceSession.id == session_id)
    )


def save_voice_turn(row: VoiceTurn) -> VoiceTurn:
    session = get_session()
    session.add(row)
    session.flush()
    return row


def list_voice_turns(session_id: uuid.UUID) -> list[VoiceTurn]:
    return list(
        get_session().scalars(
            select(VoiceTurn)
            .where(VoiceTurn.session_id == session_id)
            .order_by(VoiceTurn.created_at)
        )
    )
