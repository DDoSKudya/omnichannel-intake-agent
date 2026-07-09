import uuid

from app.analysis.factory import get_analyzer
from app.analysis.schemas import AnalyzerFn
from app.core.config import settings
from app.intake.models import IntakeRequest
from app.intake.repository import save_intake_request
from app.intake.schemas import IntakeInput, IntakeResult
from app.intake.types import IntakeMetadata, SourcePayload

_VOICE_TEXT_SLOTS = ("issue_description", "customer_name", "contact")


def run_intake_pipeline(
    intake_input: IntakeInput,
    *,
    analyzer: AnalyzerFn | None = None,
) -> IntakeResult:
    analyzer_fn = analyzer or get_analyzer(settings)
    normalized_text = _normalize_text(intake_input)
    analysis = analyzer_fn(normalized_text, intake_input.collected)

    result = IntakeResult(
        channel=intake_input.channel,
        request_type=analysis.request_type,
        summary=analysis.summary,
        details=analysis.details,
        needs_human=analysis.needs_human,
        analysis_provider=analysis.provider,
        source_payload=_build_source_payload(intake_input),
    )

    save_intake_request(
        IntakeRequest(
            channel=result.channel,
            request_type=result.request_type,
            summary=result.summary,
            details=result.details,
            needs_human=result.needs_human,
            source_payload=result.source_payload,
            analysis_provider=result.analysis_provider,
            voice_session_id=_parse_voice_session_id(intake_input.metadata),
        )
    )
    return result


def _normalize_text(intake_input: IntakeInput) -> str:
    if intake_input.channel != "voice" or not intake_input.collected:
        return intake_input.raw_text.strip()

    parts = [
        value.strip()
        for key in _VOICE_TEXT_SLOTS
        if (value := intake_input.collected.get(key, "")).strip()
    ]
    return ". ".join(parts) if parts else intake_input.raw_text.strip()


def _build_source_payload(intake_input: IntakeInput) -> SourcePayload:
    payload: SourcePayload = {"raw_text": intake_input.raw_text}
    if intake_input.collected:
        payload["collected"] = intake_input.collected
    if intake_input.metadata:
        payload["metadata"] = intake_input.metadata
    return payload


def _parse_voice_session_id(metadata: IntakeMetadata) -> uuid.UUID | None:
    voice_session_id = metadata.get("voice_session_id")
    return None if voice_session_id is None else uuid.UUID(voice_session_id)
