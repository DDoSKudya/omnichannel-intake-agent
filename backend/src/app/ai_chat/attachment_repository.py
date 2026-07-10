import uuid

from sqlalchemy import select

from app.ai_chat.models import VoiceTurn, VoiceTurnAttachment
from app.core.db import get_session


def save_voice_turn_attachment(row: VoiceTurnAttachment) -> VoiceTurnAttachment:
    session = get_session()
    session.add(row)
    session.flush()
    return row


def get_voice_turn_attachment(attachment_id: uuid.UUID) -> VoiceTurnAttachment | None:
    return get_session().scalar(
        select(VoiceTurnAttachment).where(VoiceTurnAttachment.id == attachment_id)
    )


def list_voice_session_attachments(session_id: uuid.UUID) -> list[VoiceTurnAttachment]:
    return list(
        get_session().scalars(
            select(VoiceTurnAttachment)
            .join(VoiceTurn, VoiceTurn.id == VoiceTurnAttachment.voice_turn_id)
            .where(VoiceTurn.session_id == session_id)
            .order_by(VoiceTurnAttachment.created_at)
        )
    )
