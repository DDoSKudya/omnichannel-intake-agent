import uuid
from typing import cast

from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.ai_chat.models import VoiceSession, VoiceTurn
from app.ai_chat.serialization import to_voice_turn_read
from app.core.db import get_session
from app.intake.attachment_models import IntakeAttachment
from app.intake.attachments import attachment_download_path, build_attachment_read
from app.intake.models import IntakeRequest
from app.intake.schemas import (
    Channel,
    IntakeRequestDetail,
    IntakeRequestListItem,
    RequestStatus,
)
from app.intake.types import empty_intake_details


def save_intake_request(row: IntakeRequest) -> IntakeRequest:
    session = get_session()
    session.add(row)
    session.flush()
    return row


def get_intake_request(request_id: uuid.UUID) -> IntakeRequest | None:
    return get_session().scalar(select(IntakeRequest).where(IntakeRequest.id == request_id))


def get_intake_request_detail(request_id: uuid.UUID) -> IntakeRequestDetail | None:
    row = get_session().scalar(
        select(IntakeRequest)
        .options(
            selectinload(IntakeRequest.voice_session)
            .selectinload(VoiceSession.turns)
            .selectinload(VoiceTurn.attachments),
            selectinload(IntakeRequest.attachments),
        )
        .where(IntakeRequest.id == request_id)
    )
    return None if row is None else to_intake_request_detail(row)


def list_intake_requests(
    *,
    channel: Channel | None = None,
    needs_human: bool | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[IntakeRequest]:
    query = select(IntakeRequest).order_by(IntakeRequest.created_at.desc())
    if channel is not None:
        query = query.where(IntakeRequest.channel == channel)
    if needs_human is not None:
        query = query.where(IntakeRequest.needs_human == needs_human)
    return list(get_session().scalars(query.limit(limit).offset(offset)))


def list_intake_request_items(
    *,
    channel: Channel | None = None,
    needs_human: bool | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[IntakeRequestListItem]:
    rows = list_intake_requests(
        channel=channel,
        needs_human=needs_human,
        limit=limit,
        offset=offset,
    )
    if not rows:
        return []

    session = get_session()
    request_ids = [row.id for row in rows]
    count_rows = session.execute(
        select(IntakeAttachment.intake_request_id, func.count())
        .where(IntakeAttachment.intake_request_id.in_(request_ids))
        .group_by(IntakeAttachment.intake_request_id)
    ).all()
    counts: dict[uuid.UUID, int] = {request_id: int(count) for request_id, count in count_rows}

    return [
        IntakeRequestListItem(
            id=row.id,
            channel=cast(Channel, row.channel),
            request_type=row.request_type,
            summary=row.summary,
            details=row.details or empty_intake_details(),
            needs_human=row.needs_human,
            status=cast(RequestStatus, row.status),
            attachment_count=counts.get(row.id, 0),
            created_at=row.created_at,
        )
        for row in rows
    ]


def to_intake_request_detail(row: IntakeRequest) -> IntakeRequestDetail:
    voice_turns = (
        [to_voice_turn_read(turn) for turn in row.voice_session.turns]
        if row.voice_session is not None
        else []
    )
    attachments = [
        build_attachment_read(
            attachment_id=item.id,
            original_filename=item.original_filename,
            content_type=item.content_type,
            size_bytes=item.size_bytes,
            created_at=item.created_at,
            download_url=attachment_download_path(item.id),
        )
        for item in row.attachments
    ]
    return IntakeRequestDetail.model_validate(
        {
            "id": row.id,
            "channel": row.channel,
            "request_type": row.request_type,
            "summary": row.summary,
            "details": row.details,
            "needs_human": row.needs_human,
            "status": row.status,
            "analysis_provider": row.analysis_provider,
            "source_payload": row.source_payload,
            "voice_session_id": row.voice_session_id,
            "voice_turns": voice_turns,
            "attachments": attachments,
            "created_at": row.created_at,
        }
    )


def update_intake_request_status(request_id: uuid.UUID, status: str) -> IntakeRequest | None:
    row = get_intake_request(request_id)
    if row is None:
        return None
    row.status = status
    get_session().flush()
    return row


def delete_intake_request(request_id: uuid.UUID) -> bool:
    row = get_intake_request(request_id)
    if row is None:
        return False
    get_session().delete(row)
    get_session().flush()
    return True
