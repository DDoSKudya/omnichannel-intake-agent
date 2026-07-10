from typing import cast

from app.ai_chat.models import VoiceTurn, VoiceTurnAttachment
from app.intake.attachments import build_attachment_read, chat_attachment_download_path
from app.intake.schemas import IntakeAttachmentRead, VoiceRole, VoiceTurnRead


def to_attachment_read(row: VoiceTurnAttachment) -> IntakeAttachmentRead:
    return build_attachment_read(
        attachment_id=row.id,
        original_filename=row.original_filename,
        content_type=row.content_type,
        size_bytes=row.size_bytes,
        created_at=row.created_at,
        download_url=chat_attachment_download_path(row.id),
    )


def to_voice_turn_read(turn: VoiceTurn) -> VoiceTurnRead:
    return VoiceTurnRead(
        role=cast(VoiceRole, turn.role),
        message=turn.message,
        created_at=turn.created_at,
        step_key=turn.step_key,
        attachments=[to_attachment_read(item) for item in turn.attachments],
    )
