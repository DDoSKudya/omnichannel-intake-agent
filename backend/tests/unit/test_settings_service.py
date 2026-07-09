from unittest.mock import MagicMock, patch

import pytest

from app.settings.runtime import RuntimeSettings
from app.settings.schemas import AiSettingsPatch, SettingsPatch
from app.settings.service import SettingsValidationError, update_settings


@patch("app.settings.service.get_runtime_settings")
@patch("app.settings.service.check_ollama_available", return_value=False)
def test_update_settings_rejects_ollama_when_unavailable(
    _mock_health: MagicMock,
    mock_get_runtime: MagicMock,
) -> None:
    mock_get_runtime.return_value = RuntimeSettings(
        ai_provider="rule_based",
        ai_fallback_to_rule_based=True,
        tts_enabled=False,
        ollama_base_url="http://ollama:11434",
        ollama_model="llama3.2:3b",
        openai_api_key="",
        openai_model="gpt-4o-mini",
        kokoro_base_url="http://kokoro:8880",
    )
    patch_body = SettingsPatch(ai=AiSettingsPatch(provider="ollama"))
    with pytest.raises(SettingsValidationError, match="ollama is not available"):
        update_settings(patch_body)


@patch("app.settings.service.get_runtime_settings")
def test_update_settings_rejects_openai_without_api_key(mock_get_runtime: MagicMock) -> None:
    mock_get_runtime.return_value = RuntimeSettings(
        ai_provider="rule_based",
        ai_fallback_to_rule_based=True,
        tts_enabled=False,
        ollama_base_url="http://ollama:11434",
        ollama_model="llama3.2:3b",
        openai_api_key="",
        openai_model="gpt-4o-mini",
        kokoro_base_url="http://kokoro:8880",
    )
    patch_body = SettingsPatch(ai=AiSettingsPatch(provider="openai"))
    with pytest.raises(SettingsValidationError, match="OPENAI_API_KEY"):
        update_settings(patch_body)
