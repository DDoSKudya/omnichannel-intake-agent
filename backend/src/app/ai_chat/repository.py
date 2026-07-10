import uuid

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.ai_chat.models import VoiceSession, VoiceTurn
from app.core.db import get_session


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
        .options(
            selectinload(VoiceSession.turns).selectinload(VoiceTurn.attachments),
        )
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
            .options(selectinload(VoiceTurn.attachments))
            .where(VoiceTurn.session_id == session_id)
            .order_by(VoiceTurn.created_at)
        )
    )


def list_voice_sessions_for_client(client_key: str, *, limit: int = 30) -> list[VoiceSession]:
    return list(
        get_session().scalars(
            select(VoiceSession)
            .where(VoiceSession.client_key == client_key)
            .order_by(VoiceSession.updated_at.desc())
            .limit(limit)
        )
    )


def delete_voice_session(session_id: uuid.UUID, client_key: str) -> bool:
    row = get_voice_session(session_id)
    if row is None or row.client_key != client_key:
        return False
    session = get_session()
    session.delete(row)
    session.flush()
    return True
