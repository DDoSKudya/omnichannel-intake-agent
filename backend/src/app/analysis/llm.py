import json

import httpx
from pydantic import BaseModel, Field

from app.analysis.schemas import AnalysisResult
from app.intake.types import CollectedSlots, IntakeDetails, empty_intake_details
from app.settings.schemas import AiProvider

SYSTEM_PROMPT = (
    "You analyze customer intake messages. "
    "Return only valid JSON with keys: request_type, summary, details, needs_human. "
    "request_type must be one of: billing, support, sales, general, unknown. "
    "summary is a short English sentence. "
    "details may include customer_name, company_name, city_or_region, contact, "
    "preferred_contact_method, callback_time, account_or_order_id, product_or_service, "
    "urgency, issue_started_when, issue_description."
)


class ChatAnalysisPayload(BaseModel):
    request_type: str
    summary: str
    details: IntakeDetails = Field(default_factory=empty_intake_details)
    needs_human: bool


def build_user_prompt(text: str, collected: CollectedSlots) -> str:
    parts = [f"Message:\n{text}"]
    if collected:
        parts.append(f"Collected slots:\n{json.dumps(collected)}")
    return "\n\n".join(parts)


def parse_analysis_content(content: str, provider: AiProvider) -> AnalysisResult:
    payload = ChatAnalysisPayload.model_validate_json(content)
    return AnalysisResult(
        request_type=payload.request_type,
        summary=payload.summary,
        details=payload.details,
        needs_human=payload.needs_human,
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
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_user_prompt(text, collected)},
        ],
        "response_format": {"type": "json_object"},
    }

    url = f"{base_url.rstrip('/')}/v1/chat/completions"
    with httpx.Client(timeout=timeout) as client:
        response = client.post(url, headers=headers, json=payload)
        response.raise_for_status()
        data = response.json()

    content = data["choices"][0]["message"]["content"]
    if not isinstance(content, str):
        msg = "invalid LLM response content"
        raise ValueError(msg)
    return parse_analysis_content(content, provider)
