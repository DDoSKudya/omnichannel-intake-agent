import uuid
from datetime import UTC, datetime

from fastapi import UploadFile

from app.ai_chat.attachment_repository import list_voice_session_attachments
from app.ai_chat.attachments import persist_voice_turn_attachments
from app.ai_chat.dialogue import (
    INITIAL_STEP,
    apply_user_reply,
    get_bot_message,
    parse_active_step,
    resolve_rule_step,
)
from app.ai_chat.intake_checklist import intake_slots_only
from app.ai_chat.intake_flow import (
    advance_llm_intake,
    intake_ready_for_preview,
    is_llm_intake_mode,
    mark_llm_intake_mode,
    should_send_optional_offer_prompt,
    with_progress_step,
)
from app.ai_chat.llm_dialogue import (
    DIALOGUE_LLM_ERRORS,
    DIALOGUE_LLM_STEP,
    LlmChatTurn,
    attachment_context_note,
    build_turns_from_transcript,
    encode_image_attachments,
    format_transcript,
    is_llm_dialogue_step,
    request_llm_chat_turn,
    sync_intake_slots_from_transcript,
    uses_llm_chat,
)
from app.ai_chat.models import VoiceSession, VoiceTurn
from app.ai_chat.prompts import (
    DialogueLocale,
    attachment_only_nudge,
    attachment_turn_message,
    confirmation_message,
    optional_offer_prompt,
    parse_locale,
    prepare_review_message,
    resume_after_preview_message,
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
from app.intake.attachment_models import IntakeAttachment
from app.intake.attachment_repository import save_intake_attachment
from app.intake.attachments import persist_intake_attachments
from app.intake.pipeline import preview_intake_pipeline, run_intake_pipeline
from app.intake.repository import get_intake_request_detail
from app.intake.schemas import IntakeAttachmentRead, IntakeInput, IntakePreview, VoiceRole
from app.intake.types import CollectedSlots
from app.settings.runtime import RuntimeSettings, get_runtime_settings


class VoiceSessionNotFoundError(LookupError): ...


class VoiceSessionCompletedError(RuntimeError): ...


class VoiceSessionPendingConfirmError(RuntimeError): ...


class VoiceSessionNotPendingConfirmError(RuntimeError): ...


class VoiceSessionNotReadyError(RuntimeError): ...


_TITLE_MAX = 48


def create_voice_session(
    client_key: str | None = None,
    *,
    locale: str | None = None,
) -> VoiceSessionCreateResponse:
    dialogue_locale = parse_locale(locale)
    runtime = get_runtime_settings()

    if uses_llm_chat(runtime):
        return _create_llm_voice_session(client_key, dialogue_locale, runtime)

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

    runtime = get_runtime_settings()
    if is_llm_intake_mode(session.collected_data) or is_llm_dialogue_step(session.current_step):
        return await _reply_with_llm(session, text, uploads, runtime)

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
    session.collected_data = result.collected
    transcript = _build_transcript(list_voice_turns(session.id))
    session.collected_data = with_session_locale(
        sync_intake_slots_from_transcript(runtime, transcript, session.collected_data)[0],
        locale,
    )
    if result.done:
        response = _prepare_session_confirmation(session, session.collected_data)
        response.user_message = user_display
        response.user_attachments = user_attachments
        return response

    session.current_step = result.next_step
    bot_message = get_bot_message(
        result.next_step,
        collected=session.collected_data,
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


def prepare_voice_session(session_id: uuid.UUID) -> VoiceSessionReplyResponse:
    session = get_voice_session(session_id)
    if session is None:
        raise VoiceSessionNotFoundError(session_id)
    if session.status == "completed":
        raise VoiceSessionCompletedError(session_id)
    if session.status == "pending_confirm":
        raise VoiceSessionPendingConfirmError(session_id)
    if session.current_step != DIALOGUE_LLM_STEP and not is_llm_intake_mode(session.collected_data):
        msg = "only AI chat sessions can be prepared for review"
        raise VoiceSessionNotReadyError(msg)

    turns = list_voice_turns(session.id)
    if not any(turn.role == "user" for turn in turns):
        msg = "at least one user message is required"
        raise VoiceSessionNotReadyError(msg)

    runtime = get_runtime_settings()
    locale = session_locale(session.collected_data)
    transcript = _build_transcript(turns)
    session.collected_data = with_session_locale(
        sync_intake_slots_from_transcript(runtime, transcript, session.collected_data)[0],
        locale,
    )

    bot_message = prepare_review_message(locale)
    _record_turn(session.id, role="bot", message=bot_message, step_key=DIALOGUE_LLM_STEP)

    return _prepare_session_confirmation(session, session.collected_data)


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


def dismiss_voice_session_preview(session_id: uuid.UUID) -> VoiceSessionDetail:
    session = get_voice_session(session_id)
    if session is None:
        raise VoiceSessionNotFoundError(session_id)
    if session.status == "completed":
        raise VoiceSessionCompletedError(session_id)
    if session.status != "pending_confirm":
        return get_voice_session_detail(session_id)

    locale = session_locale(session.collected_data)
    session.status = "active"
    session.current_step = DIALOGUE_LLM_STEP
    bot_message = resume_after_preview_message(locale)
    _record_turn(session.id, role="bot", message=bot_message, step_key=DIALOGUE_LLM_STEP)
    return get_voice_session_detail(session_id)


def _prepare_session_confirmation(
    session: VoiceSession,
    collected: CollectedSlots,
) -> VoiceSessionReplyResponse:
    runtime = get_runtime_settings()
    transcript = _build_transcript(list_voice_turns(session.id))
    locale = session_locale(collected)
    collected = with_session_locale(
        sync_intake_slots_from_transcript(runtime, transcript, collected)[0],
        locale,
    )
    session.current_step = "done"
    session.collected_data = with_session_locale(
        intake_slots_only(collected),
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
    normalized_collected = with_session_locale(intake_slots_only(collected), locale)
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
    step_key: str,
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
    lines: list[str] = []
    for turn in turns:
        speaker = "Assistant" if turn.role == "bot" else "Specialist"
        message = turn.message.strip()
        if turn.attachments:
            names = ", ".join(item.original_filename for item in turn.attachments)
            attachment_note = f"[attachments: {names}]"
            message = f"{message} {attachment_note}".strip() if message else attachment_note
        lines.append(f"{speaker}: {message}")
    return "\n".join(lines)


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


def _create_llm_voice_session(
    client_key: str | None,
    dialogue_locale: DialogueLocale,
    runtime: RuntimeSettings,
) -> VoiceSessionCreateResponse:
    collected = with_session_locale({}, dialogue_locale)
    collected = mark_llm_intake_mode(with_progress_step(collected, INITIAL_STEP))
    session = save_voice_session(
        VoiceSession(
            status="active",
            current_step=DIALOGUE_LLM_STEP,
            collected_data=collected,
            client_key=client_key,
        )
    )

    starter = (
        "A technical specialist opened a new intake chat to register a customer ticket. "
        "Greet them briefly and ask for the customer's name to start the ticket."
        if dialogue_locale == "en"
        else "Технический специалист открыл чат для оформления заявки по клиенту. "
        "Кратко поприветствуйте и спросите имя клиента, с которого начнём заявку."
    )
    try:
        bot_message = request_llm_chat_turn(
            runtime,
            collected,
            turns=[LlmChatTurn(role="user", message=starter)],
        )
    except DIALOGUE_LLM_ERRORS:
        if not runtime.ai_fallback_to_rule_based:
            raise
        session.current_step = INITIAL_STEP
        bot_message = get_bot_message(
            INITIAL_STEP,
            collected=session.collected_data,
            seed=str(session.id),
        )

    _record_turn(session.id, role="bot", message=bot_message, step_key=session.current_step)
    return VoiceSessionCreateResponse(
        session_id=session.id,
        status="active",
        bot_message=bot_message,
        step=session.current_step,
    )


async def _reply_with_llm(
    session: VoiceSession,
    text: str,
    uploads: list[UploadFile],
    runtime: RuntimeSettings,
) -> VoiceSessionReplyResponse:
    locale = session_locale(session.collected_data)
    filenames = [upload.filename for upload in uploads if upload.filename]
    step_key = DIALOGUE_LLM_STEP

    user_display = text or attachment_turn_message(filenames, locale)

    turn = _record_turn(
        session.id,
        role="user",
        message=user_display,
        step_key=step_key,
    )
    saved_attachments = await persist_voice_turn_attachments(turn.id, uploads)
    user_attachments = [to_attachment_read(item) for item in saved_attachments]

    image_data = encode_image_attachments(saved_attachments)
    if saved_attachments:
        note = attachment_context_note(saved_attachments, locale=locale)
        user_display = f"{user_display}{note}".strip()

    if not text and not image_data:
        bot_message = attachment_only_nudge(locale)
        _record_turn(session.id, role="bot", message=bot_message, step_key=step_key)
        return VoiceSessionReplyResponse(
            session_id=session.id,
            status="active",
            done=False,
            user_message=user_display,
            bot_message=bot_message,
            step=step_key,
            user_attachments=user_attachments,
        )

    prior_turns = list_voice_turns(session.id)
    transcript = [
        *_dialogue_turns(prior_turns[:-1]),
        (prior_turns[-1].role, user_display),
    ]
    transcript_text = format_transcript(transcript)
    collected, slots_ready_for_review = sync_intake_slots_from_transcript(
        runtime,
        transcript_text,
        session.collected_data,
    )
    collected = advance_llm_intake(collected, text)
    session.collected_data = with_session_locale(collected, locale)

    if should_send_optional_offer_prompt(session.collected_data, text):
        bot_message = optional_offer_prompt(locale)
        _record_turn(session.id, role="bot", message=bot_message, step_key=step_key)
        return VoiceSessionReplyResponse(
            session_id=session.id,
            status="active",
            done=False,
            user_message=user_display,
            bot_message=bot_message,
            step=step_key,
            user_attachments=user_attachments,
        )

    if intake_ready_for_preview(
        session.collected_data,
        text,
        slots_ready_for_review=slots_ready_for_review,
    ):
        bot_message = prepare_review_message(locale)
        _record_turn(session.id, role="bot", message=bot_message, step_key=step_key)
        response = _prepare_session_confirmation(session, session.collected_data)
        response.user_message = user_display
        response.user_attachments = user_attachments
        response.bot_message = bot_message
        return response

    chat_turns = build_turns_from_transcript(transcript, trailing_images=image_data or None)

    try:
        bot_message = request_llm_chat_turn(
            runtime,
            session.collected_data,
            chat_turns,
        )
    except DIALOGUE_LLM_ERRORS:
        if not runtime.ai_fallback_to_rule_based:
            raise
        return await _reply_with_rules_fallback(
            session,
            text or user_display,
            user_display,
            user_attachments,
        )

    session.current_step = DIALOGUE_LLM_STEP
    _record_turn(session.id, role="bot", message=bot_message, step_key=step_key)
    return VoiceSessionReplyResponse(
        session_id=session.id,
        status="active",
        done=False,
        user_message=user_display,
        bot_message=bot_message,
        step=step_key,
        user_attachments=user_attachments,
    )


async def _reply_with_rules_fallback(
    session: VoiceSession,
    text: str,
    user_display: str,
    user_attachments: list[IntakeAttachmentRead],
) -> VoiceSessionReplyResponse:
    current_step = (
        parse_active_step(session.current_step)
        if session.current_step != DIALOGUE_LLM_STEP
        else resolve_rule_step(session.collected_data)
    )
    parsed_message = parse_user_reply(current_step, text, session.collected_data)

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


def _dialogue_turns(turns: list[VoiceTurn]) -> list[tuple[str, str]]:
    return [(turn.role, turn.message) for turn in turns]
