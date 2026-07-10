from typing import Annotated, NoReturn
from uuid import UUID

from fastapi import APIRouter, File, Form, Header, HTTPException, Query, UploadFile, status

from app.ai_chat.schemas import (
    VoiceSessionConfirmResponse,
    VoiceSessionCreateResponse,
    VoiceSessionDetail,
    VoiceSessionListItem,
    VoiceSessionReplyResponse,
)
from app.ai_chat.service import (
    VoiceSessionCompletedError,
    VoiceSessionNotFoundError,
    VoiceSessionNotPendingConfirmError,
    VoiceSessionNotReadyError,
    VoiceSessionPendingConfirmError,
    confirm_voice_session,
    create_voice_session,
    dismiss_voice_session_preview,
    get_voice_session_detail,
    list_voice_sessions,
    prepare_voice_session,
    remove_voice_session,
    reply_to_voice_session,
)

router = APIRouter(tags=["ai-chat"])


def _raise_voice_http_error(
    exc: VoiceSessionNotFoundError
    | VoiceSessionCompletedError
    | VoiceSessionPendingConfirmError
    | VoiceSessionNotPendingConfirmError
    | VoiceSessionNotReadyError,
) -> NoReturn:
    match exc:
        case VoiceSessionNotFoundError():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="session not found",
            ) from None
        case VoiceSessionPendingConfirmError():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="session awaiting confirmation",
            ) from None
        case VoiceSessionNotPendingConfirmError():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="session is not awaiting confirmation",
            ) from None
        case VoiceSessionCompletedError():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="session already completed",
            ) from None
        case VoiceSessionNotReadyError():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=str(exc),
            ) from None


@router.post(
    "/ai-chat/sessions/{session_id}/prepare",
    response_model=VoiceSessionReplyResponse,
)
def post_voice_prepare(session_id: UUID) -> VoiceSessionReplyResponse:
    try:
        return prepare_voice_session(session_id)
    except (
        VoiceSessionNotFoundError,
        VoiceSessionCompletedError,
        VoiceSessionPendingConfirmError,
        VoiceSessionNotReadyError,
    ) as exc:
        _raise_voice_http_error(exc)


@router.post(
    "/ai-chat/sessions",
    status_code=status.HTTP_201_CREATED,
    response_model=VoiceSessionCreateResponse,
)
def post_voice_session(
    x_client_key: Annotated[str | None, Header(alias="X-Client-Key")] = None,
    locale: Annotated[str | None, Query(min_length=2, max_length=8)] = None,
) -> VoiceSessionCreateResponse:
    return create_voice_session(client_key=x_client_key, locale=locale)


@router.get("/ai-chat/sessions", response_model=list[VoiceSessionListItem])
def get_voice_sessions(
    client_key: Annotated[str, Query(min_length=8, max_length=64)],
) -> list[VoiceSessionListItem]:
    return list_voice_sessions(client_key)


@router.post(
    "/ai-chat/sessions/{session_id}/reply",
    response_model=VoiceSessionReplyResponse,
)
async def post_voice_reply(
    session_id: UUID,
    message: Annotated[str, Form(max_length=10_000)] = "",
    files: Annotated[list[UploadFile] | None, File()] = None,
) -> VoiceSessionReplyResponse:
    try:
        return await reply_to_voice_session(session_id, message, files or [])
    except (
        VoiceSessionNotFoundError,
        VoiceSessionCompletedError,
        VoiceSessionPendingConfirmError,
    ) as exc:
        _raise_voice_http_error(exc)
    except ValueError as exc:
        detail = str(exc)
        if "too large" in detail:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=detail,
            ) from None
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=detail,
        ) from None


@router.post(
    "/ai-chat/sessions/{session_id}/dismiss-preview",
    response_model=VoiceSessionDetail,
)
def post_voice_dismiss_preview(session_id: UUID) -> VoiceSessionDetail:
    try:
        return dismiss_voice_session_preview(session_id)
    except (VoiceSessionNotFoundError, VoiceSessionCompletedError) as exc:
        _raise_voice_http_error(exc)


@router.post(
    "/ai-chat/sessions/{session_id}/confirm",
    response_model=VoiceSessionConfirmResponse,
)
async def post_voice_confirm(
    session_id: UUID,
    files: Annotated[list[UploadFile] | None, File()] = None,
) -> VoiceSessionConfirmResponse:
    try:
        return await confirm_voice_session(session_id, files or [])
    except (
        VoiceSessionNotFoundError,
        VoiceSessionCompletedError,
        VoiceSessionNotPendingConfirmError,
    ) as exc:
        _raise_voice_http_error(exc)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=str(exc),
        ) from None


@router.get("/ai-chat/sessions/{session_id}", response_model=VoiceSessionDetail)
def get_voice_session(session_id: UUID) -> VoiceSessionDetail:
    try:
        return get_voice_session_detail(session_id)
    except VoiceSessionNotFoundError as exc:
        _raise_voice_http_error(exc)


@router.delete("/ai-chat/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_voice_session(
    session_id: UUID,
    x_client_key: Annotated[str, Header(alias="X-Client-Key")],
) -> None:
    try:
        remove_voice_session(session_id, x_client_key)
    except VoiceSessionNotFoundError as exc:
        _raise_voice_http_error(exc)
