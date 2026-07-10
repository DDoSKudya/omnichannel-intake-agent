from dataclasses import dataclass

from app.ai_chat.prompts import (
    DialogueTopic,
    detect_topic,
    get_optional_step_prompt,
    optional_offer_prompt,
    pick_prompt,
)
from app.ai_chat.reply_parser import is_skip_optional, parse_user_reply, wants_optional_details
from app.ai_chat.session_locale import session_locale
from app.ai_chat.steps import DialogueStep
from app.intake.types import CollectedSlots

REQUIRED_STEPS: tuple[DialogueStep, ...] = (
    "ask_name",
    "ask_contact",
    "ask_issue",
    "ask_callback",
)

OPTIONAL_STEPS: tuple[DialogueStep, ...] = (
    "ask_company",
    "ask_city",
    "ask_contact_method",
    "ask_product",
    "ask_urgency",
    "ask_issue_started",
    "ask_account_id",
)

ACTIVE_STEPS: tuple[DialogueStep, ...] = (
    *REQUIRED_STEPS,
    "ask_optional_offer",
    *OPTIONAL_STEPS,
)

_SLOT_BY_STEP: dict[DialogueStep, str] = {
    "ask_name": "customer_name",
    "ask_contact": "contact",
    "ask_issue": "issue_description",
    "ask_callback": "callback_time",
    "ask_company": "company_name",
    "ask_city": "city_or_region",
    "ask_contact_method": "preferred_contact_method",
    "ask_product": "product_or_service",
    "ask_urgency": "urgency",
    "ask_issue_started": "issue_started_when",
    "ask_account_id": "account_or_order_id",
}

_ACTIVE_STEP_SET: frozenset[DialogueStep] = frozenset(ACTIVE_STEPS)
_OPTIONAL_STEP_SET: frozenset[DialogueStep] = frozenset(OPTIONAL_STEPS)

INITIAL_STEP = REQUIRED_STEPS[0]
DIALOGUE_SLOT_KEYS = frozenset(_SLOT_BY_STEP.values())


@dataclass(frozen=True, slots=True)
class DialogueTurnResult:
    collected: CollectedSlots
    next_step: DialogueStep
    done: bool


def dialogue_slots(collected: CollectedSlots) -> CollectedSlots:
    return {key: value for key, value in collected.items() if key in DIALOGUE_SLOT_KEYS}


def slot_key_for_step(step: DialogueStep) -> str:
    return _SLOT_BY_STEP[step]


def parse_active_step(value: str) -> DialogueStep:
    if value not in _ACTIVE_STEP_SET:
        msg = f"unknown dialogue step: {value}"
        raise ValueError(msg)
    return value


def resolve_topic(collected: CollectedSlots) -> DialogueTopic:
    issue = collected.get("issue_description", "").strip()
    if issue:
        return detect_topic(issue)
    contact = collected.get("contact", "").strip()
    if contact:
        return detect_topic(contact)
    return "general"


def resolve_rule_step(collected: CollectedSlots) -> DialogueStep:
    for step in REQUIRED_STEPS:
        slot = _SLOT_BY_STEP[step]
        if not str(collected.get(slot, "")).strip():
            return step
    return "ask_optional_offer"


def get_bot_message(
    step: DialogueStep,
    *,
    collected: CollectedSlots | None = None,
    seed: str = "",
) -> str:
    if step == "done":
        msg = "dialogue is finished"
        raise ValueError(msg)

    slots = collected or {}
    locale = session_locale(slots)

    if step == "ask_optional_offer":
        return optional_offer_prompt(locale)

    if step in _OPTIONAL_STEP_SET:
        return get_optional_step_prompt(step, locale=locale)

    topic = resolve_topic(slots)
    name = slots.get("customer_name", "").strip() or None
    return pick_prompt(step, locale=locale, topic=topic, seed=seed or step, name=name)


def apply_user_reply(
    current_step: DialogueStep,
    collected: CollectedSlots,
    message: str,
) -> DialogueTurnResult:
    if current_step == "done":
        msg = "dialogue already finished"
        raise ValueError(msg)

    if current_step == "ask_optional_offer":
        if wants_optional_details(message, session_locale(collected)):
            return DialogueTurnResult(
                collected=collected,
                next_step=OPTIONAL_STEPS[0],
                done=False,
            )
        return DialogueTurnResult(collected=collected, next_step="done", done=True)

    if current_step in _OPTIONAL_STEP_SET:
        parsed = parse_user_reply(current_step, message, collected)
        updated = {**collected}
        if not is_skip_optional(parsed):
            updated[_SLOT_BY_STEP[current_step]] = parsed

        next_index = OPTIONAL_STEPS.index(current_step) + 1
        if next_index < len(OPTIONAL_STEPS):
            return DialogueTurnResult(
                collected=updated,
                next_step=OPTIONAL_STEPS[next_index],
                done=False,
            )
        return DialogueTurnResult(collected=updated, next_step="done", done=True)

    slot = _SLOT_BY_STEP[current_step]
    parsed = parse_user_reply(current_step, message, collected)
    updated = {**collected, slot: parsed}

    if current_step == "ask_callback":
        return DialogueTurnResult(
            collected=updated,
            next_step="ask_optional_offer",
            done=False,
        )

    next_index = REQUIRED_STEPS.index(current_step) + 1
    return DialogueTurnResult(
        collected=updated,
        next_step=REQUIRED_STEPS[next_index],
        done=False,
    )
