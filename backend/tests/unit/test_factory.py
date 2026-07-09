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
        tts_enabled=False,
        ollama_base_url="http://ollama:11434",
        ollama_model="llama3.2:3b",
        openai_api_key="",
        openai_model="gpt-4o-mini",
        kokoro_base_url="http://kokoro:8880",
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
