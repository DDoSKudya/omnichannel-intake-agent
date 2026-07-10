import pytest

from app.ai_chat.dialogue import (
    INITIAL_STEP,
    apply_user_reply,
    get_bot_message,
    parse_active_step,
)
from app.ai_chat.prompts import detect_topic, pick_prompt
from app.ai_chat.session_locale import session_locale, with_session_locale


def test_initial_step_prompts_for_name() -> None:
    assert INITIAL_STEP == "ask_name"
    message = get_bot_message(INITIAL_STEP)
    assert "name" in message.lower() or "имя" in message.lower()


def test_russian_locale_prompt() -> None:
    collected = with_session_locale({}, "ru")
    message = get_bot_message("ask_name", collected=collected, seed="session-1")
    assert any(word in message.lower() for word in ("здравствуйте", "добрый", "имя"))


def test_session_locale_detects_cyrillic_without_locale_key() -> None:
    collected = {"customer_name": "Игорь", "issue_description": "Не работает интернет"}

    assert session_locale(collected) == "ru"


def test_apply_user_reply_advances_through_steps() -> None:
    collected: dict[str, str] = {}

    result = apply_user_reply("ask_name", collected, "Anna")
    assert result.done is False
    assert result.next_step == "ask_contact"
    assert result.collected == {"customer_name": "Anna"}

    result = apply_user_reply(result.next_step, result.collected, "+38269123456")
    assert result.next_step == "ask_issue"
    assert result.collected["contact"] == "38269123456"

    result = apply_user_reply(result.next_step, result.collected, "Device not connecting")
    assert result.next_step == "ask_callback"
    assert result.collected["issue_description"] == "Device not connecting"

    result = apply_user_reply(result.next_step, result.collected, "tomorrow morning")
    assert result.next_step == "ask_optional_offer"
    assert result.done is False
    assert result.collected["callback_time"] == "tomorrow morning"

    result = apply_user_reply(result.next_step, result.collected, "no")
    assert result.done is True
    assert result.next_step == "done"


def test_topic_specific_callback_prompt() -> None:
    collected = {
        "customer_name": "Ivan",
        "contact": "+38269123456",
        "issue_description": "I was charged twice for my subscription",
    }
    billing = get_bot_message("ask_callback", collected=collected, seed="billing-case")
    general = get_bot_message(
        "ask_callback",
        collected={**collected, "issue_description": "Just checking in"},
        seed="billing-case",
    )
    assert billing != general
    assert (
        "billing" in billing.lower() or "charge" in billing.lower() or "payment" in billing.lower()
    )


def test_detect_topic_supports_russian() -> None:
    assert detect_topic("Меня дважды списали за подписку") == "billing"
    assert detect_topic("Устройство не работает") == "support"


def test_pick_prompt_is_stable_for_seed() -> None:
    first = pick_prompt("ask_name", locale="en", topic="general", seed="stable")
    second = pick_prompt("ask_name", locale="en", topic="general", seed="stable")
    assert first == second


def test_apply_user_reply_strips_message() -> None:
    result = apply_user_reply("ask_name", {}, "  Anna  ")
    assert result.collected["customer_name"] == "Anna"


def test_get_bot_message_rejects_done_step() -> None:
    with pytest.raises(ValueError, match="finished"):
        get_bot_message("done")


def test_apply_user_reply_rejects_done_step() -> None:
    with pytest.raises(ValueError, match="finished"):
        apply_user_reply("done", {}, "too late")


def test_parse_active_step_rejects_unknown_value() -> None:
    with pytest.raises(ValueError, match="unknown dialogue step"):
        parse_active_step("ask_favorite_color")
