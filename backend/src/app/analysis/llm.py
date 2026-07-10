import json

import httpx

from app.analysis.schemas import AnalysisResult
from app.intake.locale import resolve_analysis_locale
from app.intake.types import CollectedSlots, sanitize_intake_details
from app.settings.schemas import AiProvider

_VALID_REQUEST_TYPES = frozenset({"billing", "support", "sales", "general", "unknown"})
_NEEDS_HUMAN_TYPES = frozenset({"billing", "support", "unknown"})
_INVALID_RESPONSE = "invalid LLM response content"


def build_system_prompt(text: str, collected: CollectedSlots) -> str:
    locale = resolve_analysis_locale(collected, text)
    language = "Russian" if locale == "ru" else "English"
    return (
        "You analyze customer intake messages. "
        "Return only valid JSON with keys: request_type, summary, details, needs_human. "
        "request_type must be one of: billing, support, sales, general, unknown. "
        f"summary is a short {language} sentence. "
        "details: include only known fields with non-empty string values; "
        "omit unknown fields, never use null. "
        "needs_human is a required boolean. "
        "details may include customer_name, company_name, city_or_region, contact, "
        "preferred_contact_method, callback_time, account_or_order_id, product_or_service, "
        "urgency, issue_started_when, issue_description."
    )


def normalize_request_type(value: object) -> str:
    if not isinstance(value, str):
        return "unknown"
    normalized = value.strip().lower()
    return normalized if normalized in _VALID_REQUEST_TYPES else "unknown"


def build_user_prompt(text: str, collected: CollectedSlots) -> str:
    parts = [f"Message:\n{text}"]
    if collected:
        parts.append(f"Collected slots:\n{json.dumps(collected)}")
    return "\n\n".join(parts)


def _parse_payload_object(content: str) -> dict[str, object]:
    try:
        data = json.loads(content)
    except json.JSONDecodeError as exc:
        raise ValueError(_INVALID_RESPONSE) from exc
    if not isinstance(data, dict):
        raise ValueError(_INVALID_RESPONSE)
    return data


def _extract_summary(value: object) -> str:
    if not isinstance(value, str) or not (summary := value.strip()):
        raise ValueError(_INVALID_RESPONSE)
    return summary


def _resolve_needs_human(value: object, request_type: str) -> bool:
    if isinstance(value, bool):
        return value
    return request_type in _NEEDS_HUMAN_TYPES


def parse_analysis_content(content: str, provider: AiProvider) -> AnalysisResult:
    data = _parse_payload_object(content)
    request_type = normalize_request_type(data.get("request_type"))
    return AnalysisResult(
        request_type=request_type,
        summary=_extract_summary(data.get("summary")),
        details=sanitize_intake_details(data.get("details")),
        needs_human=_resolve_needs_human(data.get("needs_human"), request_type),
        provider=provider,
    )


def request_chat_analysis(
    *,
    base_url: str,
    model: str,
    provider: AiProvider,
    text: str,
    collected: CollectedSlots,
    api_key: str | None = None,
    timeout: float = 30.0,
) -> AnalysisResult:
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": build_system_prompt(text, collected)},
            {"role": "user", "content": build_user_prompt(text, collected)},
        ],
        "response_format": {"type": "json_object"},
    }

    url = f"{base_url.rstrip('/')}/v1/chat/completions"
    with httpx.Client(timeout=timeout) as client:
        try:
            response = client.post(url, headers=headers, json=payload)
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 401:
                raise ValueError("api key is invalid or expired") from exc
            if exc.response.status_code == 429:
                raise ValueError("api quota exceeded or rate limited") from exc
            raise
        data = response.json()

    content = data["choices"][0]["message"]["content"]
    if not isinstance(content, str):
        raise ValueError(_INVALID_RESPONSE)
    return parse_analysis_content(content, provider)
