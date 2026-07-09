import pytest

from app.voice_channel.dialogue import (
    INITIAL_STEP,
    apply_user_reply,
    get_bot_message,
    parse_active_step,
)


def test_initial_step_prompts_for_name() -> None:
    assert INITIAL_STEP == "ask_name"
    assert "name" in get_bot_message(INITIAL_STEP).lower()


def test_apply_user_reply_advances_through_steps() -> None:
    collected: dict[str, str] = {}

    result = apply_user_reply("ask_name", collected, "Anna")
    assert result.done is False
    assert result.next_step == "ask_contact"
    assert result.collected == {"customer_name": "Anna"}

    result = apply_user_reply(result.next_step, result.collected, "+38269123456")
    assert result.next_step == "ask_issue"
    assert result.collected["contact"] == "+38269123456"

    result = apply_user_reply(result.next_step, result.collected, "Device not connecting")
    assert result.next_step == "ask_callback"
    assert result.collected["issue_description"] == "Device not connecting"

    result = apply_user_reply(result.next_step, result.collected, "tomorrow morning")
    assert result.done is True
    assert result.next_step == "done"
    assert result.collected["callback_time"] == "tomorrow morning"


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
