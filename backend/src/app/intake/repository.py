import uuid

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.db import get_session
from app.intake.models import IntakeRequest
from app.intake.schemas import Channel, IntakeRequestDetail, IntakeRequestListItem, VoiceTurnRead
from app.voice_channel.models import VoiceSession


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
        .options(selectinload(IntakeRequest.voice_session).selectinload(VoiceSession.turns))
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
    return [
        IntakeRequestListItem.model_validate(row)
        for row in list_intake_requests(
            channel=channel,
            needs_human=needs_human,
            limit=limit,
            offset=offset,
        )
    ]


def to_intake_request_detail(row: IntakeRequest) -> IntakeRequestDetail:
    voice_turns = (
        [VoiceTurnRead.model_validate(turn) for turn in row.voice_session.turns]
        if row.voice_session is not None
        else []
    )
    return IntakeRequestDetail.model_validate(
        {
            "id": row.id,
            "channel": row.channel,
            "request_type": row.request_type,
            "summary": row.summary,
            "details": row.details,
            "needs_human": row.needs_human,
            "analysis_provider": row.analysis_provider,
            "source_payload": row.source_payload,
            "voice_session_id": row.voice_session_id,
            "voice_turns": voice_turns,
            "created_at": row.created_at,
        }
    )
