import pytest

from app.ai_chat.intake_flow import (
    advance_llm_intake,
    intake_ready_for_preview,
    mark_llm_intake_mode,
    should_send_optional_offer_prompt,
    with_progress_step,
)
from app.ai_chat.session_locale import with_session_locale


def _base() -> dict[str, str]:
    return mark_llm_intake_mode(with_session_locale({}, "ru"))


def _required_complete() -> dict[str, str]:
    return {
        **_base(),
        "customer_name": "Игорь",
        "contact": "+38269123456",
        "issue_description": "Нет интернета",
        "callback_time": "завтра утром",
    }


def test_advance_llm_intake_stays_on_required_until_complete() -> None:
    collected = advance_llm_intake(_base(), "Клиент Игорь")
    assert collected["intake_progress_step"] == "ask_name"

    collected = {**collected, "customer_name": "Игорь"}
    collected = advance_llm_intake(collected, "Игорь")
    assert collected["intake_progress_step"] == "ask_contact"


def test_advance_llm_intake_moves_to_optional_offer_when_required_complete() -> None:
    collected = advance_llm_intake(_required_complete(), "завтра утром")
    assert collected["intake_progress_step"] == "ask_optional_offer"
    assert not intake_ready_for_preview(collected, "завтра утром")


def test_should_send_optional_offer_prompt_after_required_fields() -> None:
    collected = advance_llm_intake(_required_complete(), "завтра утром")
    assert should_send_optional_offer_prompt(collected, "завтра утром")
    assert not should_send_optional_offer_prompt(collected, "нет")


def test_advance_llm_intake_declined_optional_opens_preview() -> None:
    collected = {
        **_required_complete(),
        "intake_progress_step": "ask_optional_offer",
    }
    collected = advance_llm_intake(collected, "нет")
    assert collected["intake_optional_status"] == "declined"
    assert intake_ready_for_preview(collected, "нет")


def test_advance_llm_intake_accepted_optional_opens_preview_after_reply() -> None:
    collected = {
        **_required_complete(),
        "intake_progress_step": "ask_optional_offer",
    }
    collected = advance_llm_intake(collected, "да")
    assert collected["intake_optional_status"] == "accepted"
    assert not intake_ready_for_preview(collected, "да")

    collected = advance_llm_intake(collected, "компания Acme")
    assert collected["intake_optional_round"] == "1"
    assert intake_ready_for_preview(collected, "компания Acme")


def test_advance_llm_intake_accepted_optional_finishes_on_second_no() -> None:
    collected = {
        **_required_complete(),
        "intake_progress_step": "ask_optional_offer",
        "intake_optional_status": "accepted",
        "intake_optional_round": "0",
    }
    collected = advance_llm_intake(collected, "нет")
    assert collected["intake_optional_status"] == "done"
    assert intake_ready_for_preview(collected, "нет")


@pytest.mark.parametrize(
    ("reply", "expected_status", "ready"),
    [
        pytest.param("да", "accepted", False, id="accept-starts-optional"),
        pytest.param("нет", "declined", True, id="decline-opens-preview"),
        pytest.param("yes", "accepted", False, id="en-accept"),
        pytest.param("no", "declined", True, id="en-decline"),
    ],
)
def test_optional_offer_reply_equivalence_classes(
    reply: str,
    expected_status: str,
    ready: bool,
) -> None:
    collected = {
        **_required_complete(),
        "intake_progress_step": "ask_optional_offer",
    }
    collected = advance_llm_intake(collected, reply)
    assert collected["intake_optional_status"] == expected_status
    assert intake_ready_for_preview(collected, reply) is ready
