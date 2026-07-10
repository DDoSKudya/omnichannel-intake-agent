"""Intake checklist progress for AI chat (required → optional offer → optional fields)."""

from __future__ import annotations

from app.ai_chat.dialogue import OPTIONAL_STEPS, resolve_rule_step
from app.ai_chat.intake_checklist import (
    all_required_collected,
    missing_optional_slots,
    missing_required_slots,
    slot_label,
)
from app.ai_chat.reply_parser import (
    parse_optional_offer_reply,
    wants_finish_intake,
)
from app.ai_chat.session_locale import session_locale
from app.ai_chat.steps import DialogueStep
from app.intake.locale import LOCALE_KEY
from app.intake.types import CollectedSlots

INTAKE_CHAT_MODE_KEY = "intake_chat_mode"
INTAKE_PROGRESS_STEP_KEY = "intake_progress_step"
INTAKE_OPTIONAL_STATUS_KEY = "intake_optional_status"
INTAKE_OPTIONAL_ROUND_KEY = "intake_optional_round"

INTAKE_META_KEYS = frozenset(
    {
        LOCALE_KEY,
        INTAKE_CHAT_MODE_KEY,
        INTAKE_PROGRESS_STEP_KEY,
        INTAKE_OPTIONAL_STATUS_KEY,
        INTAKE_OPTIONAL_ROUND_KEY,
    }
)

COLLECTING_OPTIONAL_STEP = "collecting_optional"


def mark_llm_intake_mode(collected: CollectedSlots) -> CollectedSlots:
    return {**collected, INTAKE_CHAT_MODE_KEY: "llm"}


def is_llm_intake_mode(collected: CollectedSlots) -> bool:
    return collected.get(INTAKE_CHAT_MODE_KEY) == "llm"


def get_progress_step(collected: CollectedSlots) -> DialogueStep | str:
    raw = collected.get(INTAKE_PROGRESS_STEP_KEY, "").strip()
    if raw in {*OPTIONAL_STEPS, "ask_optional_offer", COLLECTING_OPTIONAL_STEP, "done"}:
        return raw
    if raw.startswith("ask_"):
        return raw
    return "ask_name"


def with_progress_step(collected: CollectedSlots, step: DialogueStep | str) -> CollectedSlots:
    return {**collected, INTAKE_PROGRESS_STEP_KEY: step}


def advance_llm_intake(collected: CollectedSlots, user_message: str) -> CollectedSlots:
    updated = dict(collected)
    locale = session_locale(updated)
    current = get_progress_step(updated)

    if not all_required_collected(updated):
        updated[INTAKE_PROGRESS_STEP_KEY] = resolve_rule_step(updated)
        return updated

    optional_status = updated.get(INTAKE_OPTIONAL_STATUS_KEY, "").strip()

    if not optional_status:
        if current != "ask_optional_offer":
            updated[INTAKE_PROGRESS_STEP_KEY] = "ask_optional_offer"
            return updated

        offer_reply = parse_optional_offer_reply(user_message, locale)
        if offer_reply == "accept":
            updated[INTAKE_OPTIONAL_STATUS_KEY] = "accepted"
            updated[INTAKE_PROGRESS_STEP_KEY] = COLLECTING_OPTIONAL_STEP
            updated[INTAKE_OPTIONAL_ROUND_KEY] = "0"
        elif offer_reply == "decline":
            updated[INTAKE_OPTIONAL_STATUS_KEY] = "declined"
            updated[INTAKE_PROGRESS_STEP_KEY] = "done"
        return updated

    if optional_status == "declined":
        updated[INTAKE_PROGRESS_STEP_KEY] = "done"
        return updated

    if optional_status == "accepted":
        rounds = int(updated.get(INTAKE_OPTIONAL_ROUND_KEY, "0") or "0") + 1
        updated[INTAKE_OPTIONAL_ROUND_KEY] = str(rounds)
        if (
            wants_finish_intake(user_message, locale)
            or parse_optional_offer_reply(user_message, locale) == "decline"
        ):
            updated[INTAKE_OPTIONAL_STATUS_KEY] = "done"
            updated[INTAKE_PROGRESS_STEP_KEY] = "done"
        else:
            updated[INTAKE_PROGRESS_STEP_KEY] = COLLECTING_OPTIONAL_STEP
        return updated

    if optional_status == "done":
        updated[INTAKE_PROGRESS_STEP_KEY] = "done"

    return updated


def intake_ready_for_preview(
    collected: CollectedSlots,
    user_message: str,
    *,
    slots_ready_for_review: bool = False,
) -> bool:
    if not all_required_collected(collected):
        return False

    optional_status = collected.get(INTAKE_OPTIONAL_STATUS_KEY, "").strip()
    if optional_status == "declined":
        return True
    if optional_status == "done":
        return True

    if optional_status == "accepted":
        rounds = int(collected.get(INTAKE_OPTIONAL_ROUND_KEY, "0") or "0")
        return rounds >= 1

    return False


def should_send_optional_offer_prompt(collected: CollectedSlots, user_message: str) -> bool:
    if not all_required_collected(collected):
        return False
    if collected.get(INTAKE_OPTIONAL_STATUS_KEY, "").strip():
        return False
    if get_progress_step(collected) != "ask_optional_offer":
        return False
    locale = session_locale(collected)
    return parse_optional_offer_reply(user_message, locale) == "unknown"


def format_phase_instructions(collected: CollectedSlots, locale: str) -> str:
    progress = get_progress_step(collected)

    if not all_required_collected(collected):
        missing = missing_required_slots(collected)
        labels = ", ".join(slot_label(key, locale) for key in missing)
        if locale == "ru":
            return (
                "Этап: обязательные поля заявки. "
                f"Сначала соберите: {labels}. "
                "Задавайте один–два чётких вопроса за раз. "
                "Не переходите к дополнительным полям, пока обязательные не заполнены."
            )
        return (
            "Phase: required ticket fields. "
            f"Collect first: {labels}. "
            "Ask one or two focused questions at a time. "
            "Do not move to optional fields until all required items are covered."
        )

    if progress == "ask_optional_offer":
        if locale == "ru":
            return (
                "Этап: обязательные поля собраны. "
                "Задайте вопрос про необязательные детали и попросите ответить «да» или «нет». "
                "Не говорите, что заявка уже создана — только после ответа специалиста."
            )
        return (
            "Phase: required fields are complete. "
            "Ask about optional details and request a clear yes or no answer. "
            "Do not say the ticket is already created — "
            "that happens only after the specialist replies."
        )

    if progress == COLLECTING_OPTIONAL_STEP:
        missing = missing_optional_slots(collected)
        if missing:
            labels = ", ".join(slot_label(key, locale) for key in missing)
            if locale == "ru":
                return (
                    "Этап: необязательные поля. "
                    f"Можно задать сразу 2–4 связанных вопроса про: {labels}. "
                    "Специалист может ответить частично или пропустить — "
                    "не настаивайте на пустых необязательных полях. "
                    "Когда данных достаточно, предложите подготовить черновик заявки."
                )
            return (
                "Phase: optional fields. "
                f"You may ask 2–4 related questions in one message about: {labels}. "
                "The specialist may answer partially or skip — "
                "do not insist on empty optional fields. "
                "When enough is captured, suggest preparing the draft for review."
            )
        if locale == "ru":
            return (
                "Этап: необязательные поля. "
                "Уточните, нужно ли добавить ещё детали, или можно готовить черновик."
            )
        return (
            "Phase: optional fields. "
            "Ask if anything else should be added, or if the draft can be prepared."
        )

    return ""
