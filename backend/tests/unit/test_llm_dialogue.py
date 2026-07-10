import json
from unittest.mock import patch

import httpx
import pytest

from app.ai_chat.llm_dialogue import (
    ChatImage,
    LlmChatTurn,
    OpenAIDialogueError,
    _ollama_model_supports_vision,
    build_dialogue_system_prompt,
    build_turns_from_transcript,
    request_llm_chat_turn,
    request_ollama_chat_turn,
    request_openai_chat_turn,
    sync_intake_slots_from_transcript,
    uses_llm_chat,
)
from app.ai_chat.session_locale import with_session_locale
from app.settings.runtime import RuntimeSettings


def _runtime(**overrides: object) -> RuntimeSettings:
    base = {
        "ai_provider": "ollama",
        "ai_fallback_to_rule_based": True,
        "ollama_base_url": "http://ollama:11434",
        "ollama_model": "llama3.2:1b",
        "openai_api_key": "",
        "openai_base_url": "https://api.openai.com",
        "openai_model": "gpt-4o-mini",
    }
    base.update(overrides)
    return RuntimeSettings(**base)  # type: ignore[arg-type]


def test_uses_llm_chat() -> None:
    assert uses_llm_chat(_runtime(ai_provider="ollama")) is True
    assert uses_llm_chat(_runtime(ai_provider="openai")) is True
    assert uses_llm_chat(_runtime(ai_provider="rule_based")) is False


def test_is_llm_dialogue_step() -> None:
    from app.ai_chat.llm_dialogue import is_llm_dialogue_step

    assert is_llm_dialogue_step("llm") is True
    assert is_llm_dialogue_step("ask_name") is False


def test_build_turns_from_transcript_attaches_images_to_last_user_turn() -> None:
    image = ChatImage(base64_data="abc123", mime_type="image/png")
    turns = build_turns_from_transcript(
        [("bot", "Hello"), ("user", "See photo")],
        trailing_images=[image],
    )
    assert turns[-1].images == (image,)
    assert turns[0].images == ()


def test_build_dialogue_system_prompt_includes_intake_checklist() -> None:
    prompt = build_dialogue_system_prompt("en", with_session_locale({}, "en"))
    assert "Required request fields" in prompt
    assert "customer name" in prompt
    assert "Still required" in prompt


@patch("app.ai_chat.llm_dialogue._request_slot_extraction")
def test_sync_intake_slots_merges_extracted_fields(mock_extract) -> None:
    mock_extract.return_value = ({"customer_name": "Anna", "contact": "+123"}, False)
    collected, ready = sync_intake_slots_from_transcript(
        _runtime(),
        "Caller: Anna, phone +123",
        with_session_locale({}, "en"),
    )
    assert collected["customer_name"] == "Anna"
    assert collected["contact"] == "+123"
    assert ready is False


def test_sync_intake_slots_uses_local_path_for_rule_based() -> None:
    runtime = _runtime(ai_provider="rule_based")
    collected, ready = sync_intake_slots_from_transcript(
        runtime,
        "Caller: My name is Anna\nCaller: +38269123456",
        with_session_locale({}, "en"),
    )
    assert collected["customer_name"] == "Anna"


def test_ollama_model_supports_vision() -> None:
    assert _ollama_model_supports_vision("llava:7b") is True
    assert _ollama_model_supports_vision("llama3.2:1b") is False


@patch("app.ai_chat.llm_dialogue.ensure_ollama_model_loaded")
def test_request_ollama_chat_turn_returns_plain_text(mock_load) -> None:
    request = httpx.Request("POST", "http://ollama:11434/api/chat")
    response = httpx.Response(
        200,
        json={"message": {"role": "assistant", "content": "How can I help you today?"}},
        request=request,
    )

    with patch("app.ai_chat.llm_dialogue.httpx.post", return_value=response) as mock_post:
        reply = request_ollama_chat_turn(
            base_url="http://ollama:11434",
            model="llama3.2:1b",
            collected=with_session_locale({}, "en"),
            turns=[LlmChatTurn(role="user", message="My router is down")],
        )

    mock_load.assert_called_once()
    mock_post.assert_called_once()
    payload = mock_post.call_args.kwargs["json"]
    assert "format" not in payload
    assert reply == "How can I help you today?"


def test_request_openai_chat_turn_returns_plain_text() -> None:
    request = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
    response = httpx.Response(
        200,
        json={"choices": [{"message": {"role": "assistant", "content": "Tell me more."}}]},
        request=request,
    )

    with patch("app.ai_chat.llm_dialogue.httpx.post", return_value=response) as mock_post:
        reply = request_openai_chat_turn(
            base_url="https://api.openai.com",
            model="gpt-4o-mini",
            api_key="sk-test",
            collected=with_session_locale({}, "en"),
            turns=[LlmChatTurn(role="user", message="Billing issue")],
        )

    mock_post.assert_called_once()
    headers = mock_post.call_args.kwargs["headers"]
    assert headers["Authorization"] == "Bearer sk-test"
    assert reply == "Tell me more."


def test_request_llm_chat_turn_dispatches_to_openai() -> None:
    runtime = _runtime(ai_provider="openai", openai_api_key="sk-test")
    with patch(
        "app.ai_chat.llm_dialogue.request_openai_chat_turn",
        return_value="Hi",
    ) as mock_openai:
        reply = request_llm_chat_turn(runtime, with_session_locale({}, "en"), [])
    mock_openai.assert_called_once()
    assert reply == "Hi"


def test_request_llm_chat_turn_openai_requires_api_key() -> None:
    runtime = _runtime(ai_provider="openai", openai_api_key="")
    with pytest.raises(OpenAIDialogueError):
        request_llm_chat_turn(runtime, with_session_locale({}, "en"), [])
