"""Intake fields the AI chat must cover (same slots as rule-based dialogue)."""

from __future__ import annotations

from app.ai_chat.dialogue import DIALOGUE_SLOT_KEYS
from app.intake.types import CollectedSlots

REQUIRED_INTAKE_SLOTS: tuple[str, ...] = (
    "customer_name",
    "contact",
    "issue_description",
    "callback_time",
)

OPTIONAL_INTAKE_SLOTS: tuple[str, ...] = (
    "company_name",
    "city_or_region",
    "preferred_contact_method",
    "product_or_service",
    "urgency",
    "issue_started_when",
    "account_or_order_id",
)

_SLOT_LABELS: dict[str, dict[str, str]] = {
    "en": {
        "customer_name": "customer name",
        "contact": "phone or email",
        "issue_description": "issue / request details",
        "callback_time": "preferred callback time",
        "company_name": "company or organization",
        "city_or_region": "city or region",
        "preferred_contact_method": "preferred contact channel",
        "product_or_service": "product or service involved",
        "urgency": "urgency (normal or urgent)",
        "issue_started_when": "when the issue started",
        "account_or_order_id": "account, subscription, or order ID",
    },
    "ru": {
        "customer_name": "имя клиента",
        "contact": "телефон или email",
        "issue_description": "суть проблемы / обращения",
        "callback_time": "удобное время для звонка",
        "company_name": "компания или организация",
        "city_or_region": "город или регион",
        "preferred_contact_method": "предпочтительный способ связи",
        "product_or_service": "продукт или услуга",
        "urgency": "срочность (обычная или срочная)",
        "issue_started_when": "когда началась проблема",
        "account_or_order_id": "ID аккаунта, подписки или заказа",
    },
}

_ISSUE_DETAIL_HINTS: dict[str, str] = {
    "en": (
        "For the issue, clarify symptoms, error messages, what was tried, "
        "and impact if the specialist's description was vague. "
        "During optional phase you may ask several related questions in one reply."
    ),
    "ru": (
        "По проблеме уточняйте симптомы, тексты ошибок, что уже пробовали "
        "и насколько мешает, если специалист ответил слишком общо. "
        "На этапе дополнительных полей можно задать несколько связанных вопросов сразу."
    ),
}


def intake_slots_only(collected: CollectedSlots) -> CollectedSlots:
    slots = {
        key: value.strip()
        for key, value in collected.items()
        if key in DIALOGUE_SLOT_KEYS and value.strip()
    }
    return _drop_echo_optional_slots(slots)


def _drop_echo_optional_slots(slots: CollectedSlots) -> CollectedSlots:
    """Drop optional values that duplicate the customer name (slot-sync artifact)."""
    name = slots.get("customer_name", "").strip().casefold()
    if not name:
        return slots
    cleaned = dict(slots)
    for key in OPTIONAL_INTAKE_SLOTS:
        if cleaned.get(key, "").strip().casefold() == name:
            del cleaned[key]
    return cleaned


def missing_required_slots(collected: CollectedSlots) -> list[str]:
    slots = intake_slots_only(collected)
    return [key for key in REQUIRED_INTAKE_SLOTS if not slots.get(key)]


def missing_optional_slots(collected: CollectedSlots) -> list[str]:
    slots = intake_slots_only(collected)
    return [key for key in OPTIONAL_INTAKE_SLOTS if not slots.get(key)]


def all_required_collected(collected: CollectedSlots) -> bool:
    return not missing_required_slots(collected)


def merge_intake_slots(
    base: CollectedSlots,
    update: CollectedSlots,
) -> CollectedSlots:
    merged = dict(base)
    for key, value in update.items():
        if key not in DIALOGUE_SLOT_KEYS:
            continue
        cleaned = value.strip()
        if cleaned:
            merged[key] = cleaned
    meta = {key: value for key, value in merged.items() if key not in DIALOGUE_SLOT_KEYS}
    return {**meta, **intake_slots_only(merged)}


def slot_label(key: str, locale: str) -> str:
    labels = _SLOT_LABELS.get(locale) or _SLOT_LABELS["en"]
    return labels.get(key, key)


def format_intake_status(collected: CollectedSlots, locale: str) -> str:
    slots = intake_slots_only(collected)
    missing_required = missing_required_slots(collected)
    missing_optional = missing_optional_slots(collected)

    if locale == "ru":
        lines = ["Текущее состояние заявки:"]
        if slots:
            for key, value in slots.items():
                lines.append(f"- {slot_label(key, locale)}: {value}")
        else:
            lines.append("- пока ничего не зафиксировано")

        if missing_required:
            labels = ", ".join(slot_label(key, locale) for key in missing_required)
            lines.append(f"Обязательно ещё собрать: {labels}.")
        else:
            lines.append("Все обязательные поля собраны.")

        if missing_optional:
            labels = ", ".join(slot_label(key, locale) for key in missing_optional)
            lines.append(
                f"Желательно уточнить по ситуации (не все сразу): {labels}."
            )
        return "\n".join(lines)

    lines = ["Current intake progress:"]
    if slots:
        for key, value in slots.items():
            lines.append(f"- {slot_label(key, locale)}: {value}")
    else:
        lines.append("- nothing captured yet")

    if missing_required:
        labels = ", ".join(slot_label(key, locale) for key in missing_required)
        lines.append(f"Still required: {labels}.")
    else:
        lines.append("All required fields are captured.")

    if missing_optional:
        labels = ", ".join(slot_label(key, locale) for key in missing_optional)
        lines.append(f"Optional to clarify when relevant (not all at once): {labels}.")
    return "\n".join(lines)


def format_required_checklist(locale: str) -> str:
    if locale == "ru":
        required = ", ".join(slot_label(key, "ru") for key in REQUIRED_INTAKE_SLOTS)
        optional = ", ".join(slot_label(key, "ru") for key in OPTIONAL_INTAKE_SLOTS)
        return (
            f"Обязательные поля заявки: {required}. "
            f"Дополнительные (по уместности): {optional}."
        )
    required = ", ".join(slot_label(key, "en") for key in REQUIRED_INTAKE_SLOTS)
    optional = ", ".join(slot_label(key, "en") for key in OPTIONAL_INTAKE_SLOTS)
    return (
        f"Required request fields: {required}. "
        f"Optional (when relevant): {optional}."
    )


def issue_detail_hint(locale: str) -> str:
    return _ISSUE_DETAIL_HINTS.get(locale) or _ISSUE_DETAIL_HINTS["en"]
