import json
from unittest.mock import MagicMock, patch

import pytest

from app.analysis.factory import get_analyzer
from app.analysis.llm import parse_analysis_content
from app.settings.runtime import RuntimeSettings
from app.settings.schemas import AiProvider


def _runtime(*, provider: AiProvider = "ollama", fallback: bool = True) -> RuntimeSettings:
    return RuntimeSettings(
        ai_provider=provider,
        ai_fallback_to_rule_based=fallback,
        ollama_base_url="http://ollama:11434",
        ollama_model="llama3.2:1b",
        openai_api_key="",
        openai_base_url="https://api.openai.com",
        openai_model="gpt-4o-mini",
    )


def test_factory_uses_rule_based_by_default() -> None:
    result = get_analyzer(_runtime(provider="rule_based"))("billing charge duplicate", {})
    assert result.provider == "rule_based"
    assert result.request_type == "billing"


@patch("app.analysis.factory.build_ollama_analyzer")
def test_factory_falls_back_when_primary_fails(mock_build: MagicMock) -> None:
    mock_build.return_value = MagicMock(side_effect=ValueError("ollama down"))
    result = get_analyzer(_runtime(provider="ollama", fallback=True))("device not working", {})
    assert result.provider == "rule_based"
    assert result.request_type == "support"


@patch("app.analysis.factory.build_ollama_analyzer")
def test_factory_propagates_when_fallback_disabled(mock_build: MagicMock) -> None:
    mock_build.return_value = MagicMock(side_effect=ValueError("ollama down"))
    with pytest.raises(ValueError, match="ollama down"):
        get_analyzer(_runtime(provider="ollama", fallback=False))("billing issue", {})


def test_parse_analysis_content_maps_fields() -> None:
    payload = json.dumps(
        {
            "request_type": "billing",
            "summary": "Duplicate charge reported.",
            "details": {"contact": "+38269123456"},
            "needs_human": True,
        }
    )
    result = parse_analysis_content(payload, "ollama")
    assert result.provider == "ollama"
    assert result.request_type == "billing"
    assert result.needs_human is True


def test_parse_analysis_content_tolerates_null_details_and_missing_needs_human() -> None:
    payload = json.dumps(
        {
            "request_type": "support",
            "summary": "Customer reports a device issue.",
            "details": {
                "issue_description": "Laptop not turning on.",
                "account_or_order_id": None,
                "urgency": None,
                "issue_started_when": None,
            },
        }
    )
    result = parse_analysis_content(payload, "ollama")
    assert result.request_type == "support"
    assert result.details == {"issue_description": "Laptop not turning on."}
    assert result.needs_human is True


def test_parse_analysis_content_defaults_needs_human_for_general() -> None:
    payload = json.dumps(
        {
            "request_type": "general",
            "summary": "General inquiry.",
            "details": {},
        }
    )
    result = parse_analysis_content(payload, "openai")
    assert result.needs_human is False


def test_parse_analysis_content_rejects_invalid_json() -> None:
    with pytest.raises(ValueError, match="invalid LLM response content"):
        parse_analysis_content("{not json", "ollama")
