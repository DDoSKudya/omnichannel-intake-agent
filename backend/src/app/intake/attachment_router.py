import uuid

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse

from app.ai_chat.attachment_repository import get_voice_turn_attachment
from app.core.config import settings
from app.intake.attachment_repository import get_intake_attachment

router = APIRouter(tags=["attachments"])


def _file_response(
    stored_filename: str,
    *,
    content_type: str,
    original_filename: str,
) -> FileResponse:
    file_path = settings.upload_path / stored_filename
    if not file_path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="attachment file missing")

    return FileResponse(
        path=file_path,
        media_type=content_type,
        filename=original_filename,
    )


@router.get("/attachments/{attachment_id}")
def download_attachment(attachment_id: uuid.UUID) -> FileResponse:
    row = get_intake_attachment(attachment_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="attachment not found")

    return _file_response(
        row.stored_filename,
        content_type=row.content_type,
        original_filename=row.original_filename,
    )


@router.get("/chat-attachments/{attachment_id}")
def download_chat_attachment(attachment_id: uuid.UUID) -> FileResponse:
    row = get_voice_turn_attachment(attachment_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="attachment not found")

    return _file_response(
        row.stored_filename,
        content_type=row.content_type,
        original_filename=row.original_filename,
    )
