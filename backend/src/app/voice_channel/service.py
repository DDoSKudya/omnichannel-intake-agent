import uuid
from datetime import UTC, datetime

from app.intake.pipeline import run_intake_pipeline
from app.intake.repository import get_intake_request_detail
from app.intake.schemas import IntakeInput, VoiceRole, VoiceTurnRead
from app.intake.types import CollectedSlots
from app.tts.factory import synthesize_speech
from app.voice_channel.dialogue import (
    INITIAL_STEP,
    DialogueStep,
    apply_user_reply,
    get_bot_message,
    parse_active_step,
)
from app.voice_channel.models import VoiceSession, VoiceTurn
from app.voice_channel.repository import (
    get_voice_session,
    get_voice_session_with_turns,
    list_voice_turns,
    save_voice_session,
    save_voice_turn,
)
from app.voice_channel.schemas import (
    VoiceSessionCreateResponse,
    VoiceSessionDetail,
    VoiceSessionReplyResponse,
)


class VoiceSessionNotFoundError(LookupError):
    pass


class VoiceSessionCompletedError(RuntimeError):
    pass


def create_voice_session() -> VoiceSessionCreateResponse:
    session = save_voice_session(
        VoiceSession(
            status="active",
            current_step=INITIAL_STEP,
            collected_data={},
        )
    )
    bot_message = get_bot_message(INITIAL_STEP)
    _record_turn(session.id, role="bot", message=bot_message, step_key=INITIAL_STEP)
    return VoiceSessionCreateResponse(
        session_id=session.id,
        status="active",
        bot_message=bot_message,
        audio_url=synthesize_speech(bot_message),
        step=INITIAL_STEP,
    )


def reply_to_voice_session(session_id: uuid.UUID, message: str) -> VoiceSessionReplyResponse:
    session = get_voice_session(session_id)
    if session is None:
        raise VoiceSessionNotFoundError(session_id)
    if session.status == "completed":
        raise VoiceSessionCompletedError(session_id)

    current_step = parse_active_step(session.current_step)
    _record_turn(session.id, role="user", message=message, step_key=current_step)

    result = apply_user_reply(current_step, session.collected_data, message)
    if result.done:
        return _finalize_session(session, result.collected)

    session.current_step = result.next_step
    session.collected_data = result.collected
    bot_message = get_bot_message(result.next_step)
    _record_turn(session.id, role="bot", message=bot_message, step_key=result.next_step)
    return VoiceSessionReplyResponse(
        session_id=session.id,
        status="active",
        done=False,
        bot_message=bot_message,
        audio_url=synthesize_speech(bot_message),
        step=result.next_step,
    )


def get_voice_session_detail(session_id: uuid.UUID) -> VoiceSessionDetail:
    session = get_voice_session_with_turns(session_id)
    if session is None:
        raise VoiceSessionNotFoundError(session_id)
    return _to_session_detail(session)


def _finalize_session(
    session: VoiceSession,
    collected: CollectedSlots,
) -> VoiceSessionReplyResponse:
    session.current_step = "done"
    session.collected_data = collected
    session.status = "completed"
    session.completed_at = datetime.now(UTC)

    transcript = _build_transcript(list_voice_turns(session.id))
    intake_row = run_intake_pipeline(
        IntakeInput(
            channel="voice",
            raw_text=transcript,
            collected=collected,
            metadata={"voice_session_id": str(session.id)},
        )
    )
    session.intake_request_id = intake_row.id

    if (intake_detail := get_intake_request_detail(intake_row.id)) is None:
        msg = "intake request missing after finalize"
        raise RuntimeError(msg)

    return VoiceSessionReplyResponse(
        session_id=session.id,
        status="completed",
        done=True,
        intake_request=intake_detail,
    )


def _record_turn(
    session_id: uuid.UUID,
    *,
    role: VoiceRole,
    message: str,
    step_key: DialogueStep,
) -> None:
    save_voice_turn(
        VoiceTurn(
            session_id=session_id,
            role=role,
            message=message,
            step_key=step_key,
        )
    )


def _build_transcript(turns: list[VoiceTurn]) -> str:
    return "\n".join(
        f"{'Agent' if turn.role == 'bot' else 'Caller'}: {turn.message}" for turn in turns
    )


def _to_session_detail(session: VoiceSession) -> VoiceSessionDetail:
    return VoiceSessionDetail(
        session_id=session.id,
        status=session.status,
        current_step=session.current_step,
        collected_data=session.collected_data,
        intake_request_id=session.intake_request_id,
        turns=[VoiceTurnRead.model_validate(turn) for turn in session.turns],
        created_at=session.created_at,
        completed_at=session.completed_at,
    )
