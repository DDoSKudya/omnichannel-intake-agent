from typing import NoReturn
from uuid import UUID

from fastapi import APIRouter, HTTPException, status

from app.voice_channel.schemas import (
    VoiceReplyCreate,
    VoiceSessionCreateResponse,
    VoiceSessionDetail,
    VoiceSessionReplyResponse,
)
from app.voice_channel.service import (
    VoiceSessionCompletedError,
    VoiceSessionNotFoundError,
    create_voice_session,
    get_voice_session_detail,
    reply_to_voice_session,
)

router = APIRouter(tags=["voice"])


def _raise_voice_http_error(
    exc: VoiceSessionNotFoundError | VoiceSessionCompletedError,
) -> NoReturn:
    match exc:
        case VoiceSessionNotFoundError():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="session not found",
            ) from None
        case VoiceSessionCompletedError():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="session already completed",
            ) from None


@router.post(
    "/voice/sessions",
    status_code=status.HTTP_201_CREATED,
    response_model=VoiceSessionCreateResponse,
)
def post_voice_session() -> VoiceSessionCreateResponse:
    return create_voice_session()


@router.post(
    "/voice/sessions/{session_id}/reply",
    response_model=VoiceSessionReplyResponse,
)
def post_voice_reply(session_id: UUID, body: VoiceReplyCreate) -> VoiceSessionReplyResponse:
    try:
        return reply_to_voice_session(session_id, body.message)
    except (VoiceSessionNotFoundError, VoiceSessionCompletedError) as exc:
        _raise_voice_http_error(exc)


@router.get("/voice/sessions/{session_id}", response_model=VoiceSessionDetail)
def get_voice_session(session_id: UUID) -> VoiceSessionDetail:
    try:
        return get_voice_session_detail(session_id)
    except VoiceSessionNotFoundError as exc:
        _raise_voice_http_error(exc)
