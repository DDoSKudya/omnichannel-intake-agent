"""AI-guided intake chat via Ollama or OpenAI (structured slots, analysis on prepare)."""

from __future__ import annotations

import base64
import logging
from dataclasses import dataclass
from pathlib import Path

import httpx
from pydantic import BaseModel

from app.ai_chat.intake_checklist import (
    format_intake_status,
    format_required_checklist,
    intake_slots_only,
    issue_detail_hint,
    merge_intake_slots,
)
from app.ai_chat.intake_flow import format_phase_instructions
from app.ai_chat.models import VoiceTurnAttachment
from app.ai_chat.session_locale import session_locale
from app.ai_chat.steps import DialogueStep
from app.analysis.ollama_runtime import OllamaRuntimeError, ensure_ollama_model_loaded
from app.core.config import settings
from app.intake.attachments import is_image_content_type
from app.intake.types import CollectedSlots
from app.settings.runtime import RuntimeSettings

logger = logging.getLogger(__name__)

DIALOGUE_LLM_STEP: DialogueStep = "llm"
_CHAT_TIMEOUT = 120.0
_SLOT_SYNC_TIMEOUT = 45.0
_OLLAMA_VISION_MARKERS = ("vision", "llava", "moondream", "bakllava")

_SLOT_EXTRACTION_SYSTEM = (
    "You extract intake ticket fields from a chat between a technical specialist "
    "and an AI assistant. The specialist describes the end customer's case. "
    "Return only valid JSON with string values for these keys: "
    "customer_name, contact, issue_description, callback_time, "
    "company_name, city_or_region, preferred_contact_method, product_or_service, "
    "urgency, issue_started_when, account_or_order_id, "
    "and ready_for_review (boolean). "
    "Use empty string for text fields not stated or clearly implied. Do not invent data. "
    "Set ready_for_review to true only when all required fields "
    "(customer_name, contact, issue_description, callback_time) have usable values, "
    "optional details were offered (accepted or declined), "
    "and the specialist explicitly wants to prepare the draft or says they are done. "
    "Set ready_for_review to false if any required field is missing, unclear, "
    "optional fields were not yet offered, or the specialist is still providing details."
)


class LlmChatError(RuntimeError): ...


class OllamaDialogueError(LlmChatError): ...


class OpenAIDialogueError(LlmChatError): ...


class SlotExtractionPayload(BaseModel):
    customer_name: str = ""
    contact: str = ""
    issue_description: str = ""
    callback_time: str = ""
    company_name: str = ""
    city_or_region: str = ""
    preferred_contact_method: str = ""
    product_or_service: str = ""
    urgency: str = ""
    issue_started_when: str = ""
    account_or_order_id: str = ""
    ready_for_review: bool = False


@dataclass(frozen=True, slots=True)
class ChatImage:
    base64_data: str
    mime_type: str


@dataclass(frozen=True, slots=True)
class LlmChatTurn:
    role: str
    message: str
    images: tuple[ChatImage, ...] = ()


def build_dialogue_system_prompt(locale: str, collected: CollectedSlots) -> str:
    language = "Russian" if locale == "ru" else "English"
    checklist = format_required_checklist(locale)
    progress = format_intake_status(collected, locale)
    detail_hint = issue_detail_hint(locale)
    phase = format_phase_instructions(collected, locale)
    return (
        "You are an intake assistant for a technical support specialist who is creating "
        "a ticket about an end customer. The specialist is your conversation partner — "
        "not the customer. "
        f"Always respond only in {language}. Never mix languages or scripts in one reply. "
        f"{checklist} "
        f"{phase} "
        "Follow the intake checklist in order: all required fields first, "
        "then offer optional details, then collect optional fields if accepted. "
        "Acknowledge what was already said. "
        "If the specialist already provided a field, confirm briefly instead of re-asking blindly. "
        f"{detail_hint} "
        "You may receive photos or file names — comment on images when visible, "
        "ask for details when a document is mentioned but not readable. "
        "Do not output JSON, bullet checklists, or a formal summary for confirmation — "
        "the specialist will review the draft separately. "
        "Never say the ticket or request has been created, submitted, or registered — "
        "that only happens after the specialist confirms it in the system. "
        "Keep replies concise (2–5 sentences), professional, and practical. "
        f"\n\n{progress}"
    )


def sync_intake_slots_from_transcript(
    runtime: RuntimeSettings,
    transcript: str,
    collected: CollectedSlots,
) -> tuple[CollectedSlots, bool]:
    if not transcript.strip():
        return collected, False
    if not uses_llm_chat(runtime):
        from app.ai_chat.local_slot_sync import sync_intake_slots_locally

        merged = sync_intake_slots_locally(transcript, collected)
        return merged, False
    try:
        slots, ready_for_review = _request_slot_extraction(runtime, transcript)
    except (LlmChatError, httpx.HTTPError, ValueError) as exc:
        logger.warning("slot extraction failed, keeping previous collected data: %s", exc)
        return collected, False
    merged = merge_intake_slots(collected, slots)
    from app.ai_chat.local_slot_sync import sync_intake_slots_locally

    merged = sync_intake_slots_locally(transcript, merged)
    return merged, ready_for_review


def request_llm_chat_turn(
    runtime: RuntimeSettings,
    collected: CollectedSlots,
    turns: list[LlmChatTurn],
) -> str:
    if runtime.ai_provider == "ollama":
        return request_ollama_chat_turn(
            base_url=runtime.ollama_base_url,
            model=runtime.ollama_model,
            collected=collected,
            turns=turns,
        )
    if runtime.ai_provider == "openai":
        if not runtime.openai_api_key:
            msg = "openai api key is not configured"
            raise OpenAIDialogueError(msg)
        return request_openai_chat_turn(
            base_url=runtime.openai_base_url,
            model=runtime.openai_model,
            api_key=runtime.openai_api_key,
            collected=collected,
            turns=turns,
        )
    msg = f"unsupported chat provider: {runtime.ai_provider}"
    raise LlmChatError(msg)


def request_ollama_chat_turn(
    *,
    base_url: str,
    model: str,
    collected: CollectedSlots,
    turns: list[LlmChatTurn],
) -> str:
    locale = session_locale(collected)
    ensure_ollama_model_loaded(base_url, model)
    system_prompt = build_dialogue_system_prompt(locale, collected)

    messages: list[dict[str, object]] = [
        {"role": "system", "content": system_prompt},
    ]
    for index, turn in enumerate(turns):
        ollama_role = "assistant" if turn.role == "bot" else "user"
        payload: dict[str, object] = {"role": ollama_role, "content": turn.message}
        if (
            turn.role == "user"
            and turn.images
            and index == len(turns) - 1
            and _ollama_model_supports_vision(model)
        ):
            payload["images"] = [image.base64_data for image in turn.images]
        messages.append(payload)

    url = f"{base_url.rstrip('/')}/api/chat"
    try:
        response = httpx.post(
            url,
            json={"model": model, "messages": messages, "stream": False},
            timeout=_CHAT_TIMEOUT,
        )
        response.raise_for_status()
        data = response.json()
    except httpx.HTTPError as exc:
        msg = "ollama chat request failed"
        raise OllamaDialogueError(msg) from exc

    content = data.get("message", {}).get("content")
    if not isinstance(content, str) or not content.strip():
        msg = "ollama returned empty chat response"
        raise OllamaDialogueError(msg)

    return content.strip()


def request_openai_chat_turn(
    *,
    base_url: str,
    model: str,
    api_key: str,
    collected: CollectedSlots,
    turns: list[LlmChatTurn],
) -> str:
    locale = session_locale(collected)
    system_prompt = build_dialogue_system_prompt(locale, collected)
    messages: list[dict[str, object]] = [
        {"role": "system", "content": system_prompt},
    ]
    for index, turn in enumerate(turns):
        openai_role = "assistant" if turn.role == "bot" else "user"
        content: str | list[dict[str, object]] = turn.message
        if turn.role == "user" and turn.images and index == len(turns) - 1:
            content = _openai_vision_content(turn.message, turn.images)
        messages.append({"role": openai_role, "content": content})

    url = f"{base_url.rstrip('/')}/v1/chat/completions"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    try:
        response = httpx.post(
            url,
            headers=headers,
            json={"model": model, "messages": messages},
            timeout=_CHAT_TIMEOUT,
        )
        response.raise_for_status()
        data = response.json()
    except httpx.HTTPError as exc:
        msg = "openai chat request failed"
        raise OpenAIDialogueError(msg) from exc

    content = data.get("choices", [{}])[0].get("message", {}).get("content")
    if not isinstance(content, str) or not content.strip():
        msg = "openai returned empty chat response"
        raise OpenAIDialogueError(msg)

    return content.strip()


def build_turns_from_transcript(
    transcript: list[tuple[str, str]],
    *,
    trailing_images: list[ChatImage] | None = None,
) -> list[LlmChatTurn]:
    if not transcript:
        return []

    result: list[LlmChatTurn] = []
    for role, message in transcript[:-1]:
        result.append(LlmChatTurn(role=role, message=message))

    last_role, last_message = transcript[-1]
    images: tuple[ChatImage, ...] = ()
    if last_role == "user" and trailing_images:
        images = tuple(trailing_images)
    result.append(LlmChatTurn(role=last_role, message=last_message, images=images))
    return result


def encode_image_attachments(attachments: list[VoiceTurnAttachment]) -> list[ChatImage]:
    encoded: list[ChatImage] = []
    for attachment in attachments:
        if not is_image_content_type(attachment.content_type):
            continue
        path = settings.upload_path / attachment.stored_filename
        if not path.is_file():
            continue
        encoded.append(
            ChatImage(
                base64_data=_encode_image_file(path),
                mime_type=attachment.content_type,
            )
        )
    return encoded


def attachment_context_note(
    attachments: list[VoiceTurnAttachment],
    *,
    locale: str,
) -> str:
    if not attachments:
        return ""
    names = ", ".join(item.original_filename for item in attachments)
    if locale == "ru":
        return f"\n[Вложения: {names}]"
    return f"\n[Attachments: {names}]"


def uses_llm_chat(runtime: RuntimeSettings) -> bool:
    """Whether new AI chat sessions should use LLM-guided intake."""
    return runtime.ai_provider in ("ollama", "openai")


def is_llm_dialogue_step(step: str) -> bool:
    """Whether an existing session is in LLM intake mode."""
    return step == DIALOGUE_LLM_STEP


def format_transcript(turns: list[tuple[str, str]]) -> str:
    lines: list[str] = []
    for role, message in turns:
        speaker = "Assistant" if role == "bot" else "Specialist"
        lines.append(f"{speaker}: {message.strip()}")
    return "\n".join(lines)


def _request_slot_extraction(
    runtime: RuntimeSettings,
    transcript: str,
) -> tuple[CollectedSlots, bool]:
    if runtime.ai_provider == "ollama":
        ensure_ollama_model_loaded(runtime.ollama_base_url, runtime.ollama_model)
        return _request_slot_extraction_api(
            base_url=runtime.ollama_base_url,
            model=runtime.ollama_model,
            transcript=transcript,
        )
    if runtime.ai_provider == "openai":
        if not runtime.openai_api_key:
            msg = "openai api key is not configured"
            raise OpenAIDialogueError(msg)
        return _request_slot_extraction_api(
            base_url=runtime.openai_base_url,
            model=runtime.openai_model,
            transcript=transcript,
            api_key=runtime.openai_api_key,
        )
    msg = f"unsupported chat provider: {runtime.ai_provider}"
    raise LlmChatError(msg)


def _request_slot_extraction_api(
    *,
    base_url: str,
    model: str,
    transcript: str,
    api_key: str | None = None,
) -> tuple[CollectedSlots, bool]:
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    url = f"{base_url.rstrip('/')}/v1/chat/completions"
    response = httpx.post(
        url,
        headers=headers,
        json={
            "model": model,
            "messages": [
                {"role": "system", "content": _SLOT_EXTRACTION_SYSTEM},
                {"role": "user", "content": f"Transcript:\n{transcript}"},
            ],
            "response_format": {"type": "json_object"},
        },
        timeout=_SLOT_SYNC_TIMEOUT,
    )
    response.raise_for_status()
    data = response.json()
    content = data.get("choices", [{}])[0].get("message", {}).get("content")
    if not isinstance(content, str) or not content.strip():
        msg = "slot extraction returned empty response"
        raise LlmChatError(msg)

    payload = SlotExtractionPayload.model_validate_json(content)
    return intake_slots_only(payload.model_dump()), payload.ready_for_review


def _openai_vision_content(text: str, images: tuple[ChatImage, ...]) -> list[dict[str, object]]:
    parts: list[dict[str, object]] = [{"type": "text", "text": text}]
    for image in images:
        parts.append(
            {
                "type": "image_url",
                "image_url": {
                    "url": f"data:{image.mime_type};base64,{image.base64_data}",
                },
            }
        )
    return parts


def _encode_image_file(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode("ascii")


def _ollama_model_supports_vision(model: str) -> bool:
    lowered = model.lower()
    return any(marker in lowered for marker in _OLLAMA_VISION_MARKERS)


DIALOGUE_LLM_ERRORS = (
    LlmChatError,
    OllamaDialogueError,
    OpenAIDialogueError,
    OllamaRuntimeError,
    httpx.HTTPError,
)
