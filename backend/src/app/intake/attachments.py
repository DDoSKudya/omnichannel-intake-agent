import mimetypes
import uuid
from datetime import datetime
from pathlib import Path

from fastapi import UploadFile

from app.core.config import settings
from app.intake.attachment_models import IntakeAttachment
from app.intake.attachment_repository import save_intake_attachment
from app.intake.models import IntakeRequest
from app.intake.schemas import IntakeAttachmentRead

IMAGE_PREFIX = "image/"


def is_image_content_type(content_type: str) -> bool:
    return content_type.startswith(IMAGE_PREFIX)


def attachment_download_path(attachment_id: uuid.UUID) -> str:
    return f"/api/v1/attachments/{attachment_id}"


def chat_attachment_download_path(attachment_id: uuid.UUID) -> str:
    return f"/api/v1/chat-attachments/{attachment_id}"


def build_attachment_read(
    *,
    attachment_id: uuid.UUID,
    original_filename: str,
    content_type: str,
    size_bytes: int,
    created_at: datetime,
    download_url: str,
) -> IntakeAttachmentRead:
    return IntakeAttachmentRead(
        id=attachment_id,
        original_filename=original_filename,
        content_type=content_type,
        size_bytes=size_bytes,
        is_image=is_image_content_type(content_type),
        download_url=download_url,
        created_at=created_at,
    )


async def save_upload_file(upload: UploadFile) -> tuple[str, str, int]:
    guessed = mimetypes.guess_type(upload.filename or "")[0]
    content_type = upload.content_type or guessed or "application/octet-stream"
    extension = Path(upload.filename or "file").suffix.lower()
    stored_name = f"{uuid.uuid4()}{extension}"
    destination = settings.upload_path / stored_name

    size = 0
    with destination.open("wb") as handle:
        while chunk := await upload.read(1024 * 1024):
            size += len(chunk)
            if size > settings.max_upload_bytes:
                destination.unlink(missing_ok=True)
                msg = "file too large"
                raise ValueError(msg)
            handle.write(chunk)

    return stored_name, content_type, size


async def persist_intake_attachments(row: IntakeRequest, files: list[UploadFile]) -> None:
    for upload in files:
        if not upload.filename:
            continue
        stored_filename, content_type, size_bytes = await save_upload_file(upload)
        save_intake_attachment(
            IntakeAttachment(
                intake_request_id=row.id,
                original_filename=upload.filename,
                stored_filename=stored_filename,
                content_type=content_type,
                size_bytes=size_bytes,
            )
        )
