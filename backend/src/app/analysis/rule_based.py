import re
from typing import Literal

from app.analysis.schemas import AnalysisResult
from app.intake.locale import AnalysisLocale, resolve_analysis_locale
from app.intake.types import CollectedSlots, IntakeDetails

EMAIL_RE = re.compile(r"[\w.+-]+@[\w.-]+\.\w+")
PHONE_RE = re.compile(r"\+?\d[\d\s\-()]{7,}\d")
NAME_RE = re.compile(
    r"(?:my name is|i am|i'm)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)",
    re.IGNORECASE,
)

_TYPE_RULES: tuple[tuple[tuple[str, ...], str], ...] = (
    (
        (
            "billing",
            "charge",
            "charged",
            "payment",
            "invoice",
            "refund",
            "duplicate",
            "оплат",
            "платёж",
            "платеж",
            "счёт",
            "счет",
            "возврат",
            "дублир",
        ),
        "billing",
    ),
    (
        (
            "broken",
            "not working",
            "doesn't work",
            "issue",
            "problem",
            "device",
            "error",
            "connect",
            "не работает",
            "проблем",
            "ошибк",
            "сломал",
            "устройств",
        ),
        "support",
    ),
    (
        (
            "buy",
            "purchase",
            "price",
            "quote",
            "sales",
            "subscription",
            "купить",
            "покуп",
            "цен",
            "подписк",
        ),
        "sales",
    ),
)
_NEEDS_HUMAN_TYPES = frozenset({"billing", "support", "unknown"})


def analyze_rule_based(text: str, collected: CollectedSlots) -> AnalysisResult:
    request_type = _classify_request_type(text)
    contact = _extract_contact(text, collected)
    customer_name = _extract_customer_name(text, collected)
    issue = _issue_text(text, collected)
    details = _build_details(collected, customer_name=customer_name, contact=contact, issue=issue)
    locale = resolve_analysis_locale(collected, text)
    summary = _build_summary(issue, contact, locale)

    return AnalysisResult(
        request_type=request_type,
        summary=summary,
        details=details,
        needs_human=request_type in _NEEDS_HUMAN_TYPES,
        provider="rule_based",
    )


def _classify_request_type(text: str) -> str:
    lowered = text.lower()
    for keywords, request_type in _TYPE_RULES:
        if any(keyword in lowered for keyword in keywords):
            return request_type
    return "general" if lowered.strip() else "unknown"


def _extract_contact(text: str, collected: CollectedSlots) -> str | None:
    if contact := collected.get("contact", "").strip():
        return contact
    if match := EMAIL_RE.search(text):
        return match.group(0)
    if match := PHONE_RE.search(text):
        return match.group(0)
    return None


def _extract_customer_name(text: str, collected: CollectedSlots) -> str | None:
    if name := collected.get("customer_name", "").strip():
        return name
    if match := NAME_RE.search(text):
        return match.group(1).strip()
    return None


def _issue_text(text: str, collected: CollectedSlots) -> str:
    if issue := collected.get("issue_description", "").strip():
        return issue
    return text.strip()


DetailSlotKey = Literal[
    "company_name",
    "city_or_region",
    "preferred_contact_method",
    "account_or_order_id",
    "product_or_service",
    "urgency",
    "issue_started_when",
]

_DETAIL_SLOT_KEYS: tuple[DetailSlotKey, ...] = (
    "company_name",
    "city_or_region",
    "preferred_contact_method",
    "account_or_order_id",
    "product_or_service",
    "urgency",
    "issue_started_when",
)


def _build_details(
    collected: CollectedSlots,
    *,
    customer_name: str | None,
    contact: str | None,
    issue: str,
) -> IntakeDetails:
    details: IntakeDetails = {}

    if customer_name:
        details["customer_name"] = customer_name
    if contact:
        details["contact"] = contact
    if issue:
        details["issue_description"] = issue

    callback_time = collected.get("callback_time", "").strip()
    if callback_time:
        details["callback_time"] = callback_time

    for key in _DETAIL_SLOT_KEYS:
        if value := collected.get(key, "").strip():
            details[key] = value

    missing_fields = [
        field
        for field, present in (
            ("customer_name", customer_name),
            ("contact", contact),
        )
        if not present
    ]
    if missing_fields:
        details["missing_fields"] = missing_fields

    return details


def _build_summary(issue: str, contact: str | None, locale: AnalysisLocale) -> str:
    if locale == "ru":
        issue_part = issue if issue else "о проблеме"
        if contact:
            return f"Клиент сообщает: {issue_part}. Контакт: {contact}."
        return f"Клиент сообщает: {issue_part}."

    issue_part = issue if issue else "an issue"
    if contact:
        return f"Customer reports {issue_part}. Contact: {contact}."
    return f"Customer reports {issue_part}."
