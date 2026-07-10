import uuid
from datetime import UTC, datetime

from fastapi import UploadFile

from app.ai_chat.attachment_repository import list_voice_session_attachments
from app.ai_chat.attachments import persist_voice_turn_attachments
from app.ai_chat.dialogue import (
    INITIAL_STEP,
    apply_user_reply,
    dialogue_slots,
    get_bot_message,
    parse_active_step,
)
from app.ai_chat.models import VoiceSession, VoiceTurn
from app.ai_chat.prompts import (
    attachment_only_nudge,
    attachment_turn_message,
    confirmation_message,
    parse_locale,
)
from app.ai_chat.reply_parser import parse_user_reply
from app.ai_chat.repository import (
    delete_voice_session,
    get_voice_session,
    get_voice_session_with_turns,
    list_voice_sessions_for_client,
    list_voice_turns,
    save_voice_session,
    save_voice_turn,
)
from app.ai_chat.schemas import (
    VoiceSessionConfirmResponse,
    VoiceSessionCreateResponse,
    VoiceSessionDetail,
    VoiceSessionListItem,
    VoiceSessionReplyResponse,
)
from app.ai_chat.serialization import to_attachment_read, to_voice_turn_read
from app.ai_chat.session_locale import session_locale, with_session_locale
from app.ai_chat.steps import DialogueStep
from app.intake.attachment_models import IntakeAttachment
from app.intake.attachment_repository import save_intake_attachment
from app.intake.attachments import persist_intake_attachments
from app.intake.pipeline import preview_intake_pipeline, run_intake_pipeline
from app.intake.repository import get_intake_request_detail
from app.intake.schemas import IntakeInput, IntakePreview, VoiceRole
from app.intake.types import CollectedSlots


class VoiceSessionNotFoundError(LookupError): ...


class VoiceSessionCompletedError(RuntimeError): ...


class VoiceSessionPendingConfirmError(RuntimeError): ...


class VoiceSessionNotPendingConfirmError(RuntimeError): ...


_TITLE_MAX = 48


def create_voice_session(
    client_key: str | None = None,
    *,
    locale: str | None = None,
) -> VoiceSessionCreateResponse:
    dialogue_locale = parse_locale(locale)
    session = save_voice_session(
        VoiceSession(
            status="active",
            current_step=INITIAL_STEP,
            collected_data=with_session_locale({}, dialogue_locale),
            client_key=client_key,
        )
    )
    bot_message = get_bot_message(
        INITIAL_STEP,
        collected=session.collected_data,
        seed=str(session.id),
    )
    _record_turn(session.id, role="bot", message=bot_message, step_key=INITIAL_STEP)
    return VoiceSessionCreateResponse(
        session_id=session.id,
        status="active",
        bot_message=bot_message,
        step=INITIAL_STEP,
    )


async def reply_to_voice_session(
    session_id: uuid.UUID,
    message: str,
    files: list[UploadFile] | None = None,
) -> VoiceSessionReplyResponse:
    session = get_voice_session(session_id)
    if session is None:
        raise VoiceSessionNotFoundError(session_id)
    if session.status == "completed":
        raise VoiceSessionCompletedError(session_id)
    if session.status == "pending_confirm":
        raise VoiceSessionPendingConfirmError(session_id)

    uploads = files or []
    text = message.strip()
    if not text and not uploads:
        msg = "message or files required"
        raise ValueError(msg)

    current_step = parse_active_step(session.current_step)
    locale = session_locale(session.collected_data)
    filenames = [upload.filename for upload in uploads if upload.filename]

    if text:
        parsed_message = parse_user_reply(current_step, text, session.collected_data)
        user_display = parsed_message
    else:
        parsed_message = None
        user_display = attachment_turn_message(filenames, locale)

    turn = _record_turn(
        session.id,
        role="user",
        message=user_display,
        step_key=current_step,
    )
    user_attachments = [
        to_attachment_read(item) for item in await persist_voice_turn_attachments(turn.id, uploads)
    ]

    if parsed_message is None:
        bot_message = attachment_only_nudge(locale)
        _record_turn(session.id, role="bot", message=bot_message, step_key=current_step)
        return VoiceSessionReplyResponse(
            session_id=session.id,
            status="active",
            done=False,
            user_message=user_display,
            bot_message=bot_message,
            step=current_step,
            user_attachments=user_attachments,
        )

    result = apply_user_reply(current_step, session.collected_data, parsed_message)
    if result.done:
        response = _prepare_session_confirmation(session, result.collected)
        response.user_message = user_display
        response.user_attachments = user_attachments
        return response

    session.current_step = result.next_step
    session.collected_data = result.collected
    bot_message = get_bot_message(
        result.next_step,
        collected=result.collected,
        seed=str(session.id),
    )
    _record_turn(session.id, role="bot", message=bot_message, step_key=result.next_step)
    return VoiceSessionReplyResponse(
        session_id=session.id,
        status="active",
        done=False,
        user_message=user_display,
        bot_message=bot_message,
        step=result.next_step,
        user_attachments=user_attachments,
    )


def get_voice_session_detail(session_id: uuid.UUID) -> VoiceSessionDetail:
    session = get_voice_session_with_turns(session_id)
    if session is None:
        raise VoiceSessionNotFoundError(session_id)
    return _to_session_detail(session)


def list_voice_sessions(client_key: str) -> list[VoiceSessionListItem]:
    sessions = list_voice_sessions_for_client(client_key)
    return [_to_session_list_item(session) for session in sessions]


def remove_voice_session(session_id: uuid.UUID, client_key: str) -> None:
    if not delete_voice_session(session_id, client_key):
        raise VoiceSessionNotFoundError(session_id)


async def confirm_voice_session(
    session_id: uuid.UUID,
    files: list[UploadFile] | None = None,
) -> VoiceSessionConfirmResponse:
    session = get_voice_session(session_id)
    if session is None:
        raise VoiceSessionNotFoundError(session_id)
    if session.status == "completed":
        raise VoiceSessionCompletedError(session_id)
    if session.status != "pending_confirm":
        raise VoiceSessionNotPendingConfirmError(session_id)

    return await _finalize_session(session, session.collected_data, files or [])


def _prepare_session_confirmation(
    session: VoiceSession,
    collected: CollectedSlots,
) -> VoiceSessionReplyResponse:
    session.current_step = "done"
    session.collected_data = with_session_locale(
        dialogue_slots(collected),
        session_locale(collected),
    )
    session.status = "pending_confirm"

    transcript = _build_transcript(list_voice_turns(session.id))
    preview = preview_intake_pipeline(
        IntakeInput(
            channel="voice",
            raw_text=transcript,
            collected=session.collected_data,
            metadata={"voice_session_id": str(session.id)},
        )
    )

    return VoiceSessionReplyResponse(
        session_id=session.id,
        status="pending_confirm",
        done=True,
        intake_preview=preview,
    )


async def _finalize_session(
    session: VoiceSession,
    collected: CollectedSlots,
    files: list[UploadFile],
) -> VoiceSessionConfirmResponse:
    locale = session_locale(collected)
    normalized_collected = with_session_locale(dialogue_slots(collected), locale)
    session.current_step = "done"
    session.collected_data = normalized_collected
    session.status = "completed"
    session.completed_at = datetime.now(UTC)

    transcript = _build_transcript(list_voice_turns(session.id))
    intake_row = run_intake_pipeline(
        IntakeInput(
            channel="voice",
            raw_text=transcript,
            collected=normalized_collected,
            metadata={"voice_session_id": str(session.id)},
        )
    )
    session.intake_request_id = intake_row.id
    _copy_voice_attachments_to_intake(session.id, intake_row.id)
    await persist_intake_attachments(intake_row, files)

    acceptance_message = confirmation_message(locale, str(intake_row.id))
    _record_turn(session.id, role="bot", message=acceptance_message, step_key="done")

    if (intake_detail := get_intake_request_detail(intake_row.id)) is None:
        msg = "intake request missing after finalize"
        raise RuntimeError(msg)

    return VoiceSessionConfirmResponse(
        session_id=session.id,
        status="completed",
        intake_request=intake_detail,
    )


def _record_turn(
    session_id: uuid.UUID,
    *,
    role: VoiceRole,
    message: str,
    step_key: DialogueStep,
) -> VoiceTurn:
    return save_voice_turn(
        VoiceTurn(
            session_id=session_id,
            role=role,
            message=message,
            step_key=step_key,
        )
    )


def _copy_voice_attachments_to_intake(session_id: uuid.UUID, intake_request_id: uuid.UUID) -> None:
    for attachment in list_voice_session_attachments(session_id):
        save_intake_attachment(
            IntakeAttachment(
                intake_request_id=intake_request_id,
                original_filename=attachment.original_filename,
                stored_filename=attachment.stored_filename,
                content_type=attachment.content_type,
                size_bytes=attachment.size_bytes,
            )
        )


def _build_transcript(turns: list[VoiceTurn]) -> str:
    return "\n".join(
        f"{'Agent' if turn.role == 'bot' else 'Caller'}: {turn.message}" for turn in turns
    )


def _session_intake_preview(session: VoiceSession) -> IntakePreview | None:
    if session.status != "pending_confirm":
        return None
    transcript = _build_transcript(list_voice_turns(session.id))
    return preview_intake_pipeline(
        IntakeInput(
            channel="voice",
            raw_text=transcript,
            collected=session.collected_data,
            metadata={"voice_session_id": str(session.id)},
        )
    )


def _to_session_detail(session: VoiceSession) -> VoiceSessionDetail:
    return VoiceSessionDetail(
        session_id=session.id,
        status=session.status,
        current_step=session.current_step,
        collected_data=session.collected_data,
        intake_request_id=session.intake_request_id,
        intake_preview=_session_intake_preview(session),
        turns=[to_voice_turn_read(turn) for turn in session.turns],
        created_at=session.created_at,
        completed_at=session.completed_at,
    )


def _to_session_list_item(session: VoiceSession) -> VoiceSessionListItem:
    return VoiceSessionListItem(
        session_id=session.id,
        status=session.status,
        title=_session_title(session),
        created_at=session.created_at,
        updated_at=session.updated_at,
    )


def _session_title(session: VoiceSession) -> str:
    turns = list_voice_turns(session.id)
    for turn in reversed(turns):
        if turn.role == "user" and turn.message.strip():
            return _truncate(turn.message)
    if turns:
        return _truncate(turns[0].message)
    return "New chat"


def _truncate(value: str) -> str:
    stripped = value.strip()
    if len(stripped) <= _TITLE_MAX:
        return stripped
    return f"{stripped[: _TITLE_MAX - 1]}…"
