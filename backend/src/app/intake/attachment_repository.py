import uuid

from sqlalchemy import select

from app.core.db import get_session
from app.intake.attachment_models import IntakeAttachment


def save_intake_attachment(row: IntakeAttachment) -> IntakeAttachment:
    session = get_session()
    session.add(row)
    session.flush()
    return row


def get_intake_attachment(attachment_id: uuid.UUID) -> IntakeAttachment | None:
    return get_session().scalar(
        select(IntakeAttachment).where(IntakeAttachment.id == attachment_id)
    )


def list_intake_attachments(request_id: uuid.UUID) -> list[IntakeAttachment]:
    return list(
        get_session().scalars(
            select(IntakeAttachment)
            .where(IntakeAttachment.intake_request_id == request_id)
            .order_by(IntakeAttachment.created_at)
        )
    )
