"""Local intake slot extraction — no Ollama or OpenAI required."""

from __future__ import annotations

from app.ai_chat.dialogue import OPTIONAL_STEPS, REQUIRED_STEPS, slot_key_for_step
from app.ai_chat.intake_checklist import intake_slots_only, merge_intake_slots
from app.ai_chat.reply_parser import (
    is_skip_optional,
    parse_optional_offer_reply,
    parse_user_reply,
)
from app.ai_chat.session_locale import session_locale
from app.analysis.rule_based import analyze_rule_based
from app.intake.types import CollectedSlots


def sync_intake_slots_locally(transcript: str, collected: CollectedSlots) -> CollectedSlots:
    messages = _specialist_messages(transcript)
    if not messages:
        return collected

    merged = dict(collected)
    merged = _apply_sequential_replies(merged, messages)
    analysis = analyze_rule_based("\n".join(messages), merged)
    merged = merge_intake_slots(
        merged,
        {
            key: value
            for key, value in analysis.details.items()
            if (
                key in {"customer_name", "contact", "callback_time"}
                and isinstance(value, str)
                and value.strip()
                and not merged.get(key, "").strip()
            )
        },
    )
    return merge_intake_slots(collected, intake_slots_only(merged))


def _apply_sequential_replies(merged: CollectedSlots, messages: list[str]) -> CollectedSlots:
    """Map each specialist reply to one dialogue step in order (not to every empty slot)."""
    locale = session_locale(merged)
    msg_i = 0

    for step in REQUIRED_STEPS:
        if msg_i >= len(messages):
            break
        message = messages[msg_i]
        msg_i += 1
        slot = slot_key_for_step(step)
        if merged.get(slot, "").strip():
            continue
        parsed = parse_user_reply(step, message, merged)
        if parsed.strip():
            merged = merge_intake_slots(merged, {slot: parsed})

    if msg_i >= len(messages):
        return merged

    if parse_optional_offer_reply(messages[msg_i], locale) != "accept":
        return merged

    msg_i += 1
    for step in OPTIONAL_STEPS:
        if msg_i >= len(messages):
            break
        message = messages[msg_i]
        msg_i += 1
        slot = slot_key_for_step(step)
        if merged.get(slot, "").strip():
            continue
        parsed = parse_user_reply(step, message, merged)
        if step in OPTIONAL_STEPS and is_skip_optional(parsed):
            continue
        if parsed.strip():
            merged = merge_intake_slots(merged, {slot: parsed})

    return merged


def _specialist_messages(transcript: str) -> list[str]:
    messages: list[str] = []
    for line in transcript.splitlines():
        if line.startswith("Specialist:"):
            message = line.removeprefix("Specialist:").strip()
        elif line.startswith("Caller:"):
            message = line.removeprefix("Caller:").strip()
        else:
            continue
        if message:
            messages.append(message)
    return messages
