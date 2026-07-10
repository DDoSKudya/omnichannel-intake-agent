import uuid

from fastapi import UploadFile

from app.ai_chat.attachment_repository import save_voice_turn_attachment
from app.ai_chat.models import VoiceTurnAttachment
from app.intake.attachments import save_upload_file


async def persist_voice_turn_attachments(
    turn_id: uuid.UUID,
    files: list[UploadFile],
) -> list[VoiceTurnAttachment]:
    saved: list[VoiceTurnAttachment] = []
    for upload in files:
        if not upload.filename:
            continue
        stored_filename, content_type, size_bytes = await save_upload_file(upload)
        saved.append(
            save_voice_turn_attachment(
                VoiceTurnAttachment(
                    voice_turn_id=turn_id,
                    original_filename=upload.filename,
                    stored_filename=stored_filename,
                    content_type=content_type,
                    size_bytes=size_bytes,
                )
            )
        )
    return saved
