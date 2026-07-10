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
        ollama_base_url="http://ollama:11434",
        ollama_model="llama3.2:1b",
        openai_api_key="",
        openai_base_url="https://api.openai.com",
        openai_model="gpt-4o-mini",
    )
    patch_body = SettingsPatch(ai=AiSettingsPatch(provider="ollama"))
    with pytest.raises(SettingsValidationError, match="ollama is not available"):
        update_settings(patch_body)


@patch("app.settings.service.get_runtime_settings")
def test_update_settings_rejects_openai_without_api_key(mock_get_runtime: MagicMock) -> None:
    mock_get_runtime.return_value = RuntimeSettings(
        ai_provider="rule_based",
        ai_fallback_to_rule_based=True,
        ollama_base_url="http://ollama:11434",
        ollama_model="llama3.2:1b",
        openai_api_key="",
        openai_base_url="https://api.openai.com",
        openai_model="gpt-4o-mini",
    )
    patch_body = SettingsPatch(ai=AiSettingsPatch(provider="openai"))
    with pytest.raises(SettingsValidationError, match="API key"):
        update_settings(patch_body)


@patch("app.settings.service.upsert_setting")
@patch("app.settings.service.get_runtime_settings")
def test_update_settings_rejects_invalid_base_url(
    mock_get_runtime: MagicMock,
    _mock_upsert: MagicMock,
) -> None:
    mock_get_runtime.return_value = RuntimeSettings(
        ai_provider="rule_based",
        ai_fallback_to_rule_based=True,
        ollama_base_url="http://ollama:11434",
        ollama_model="llama3.2:1b",
        openai_api_key="sk-test",
        openai_base_url="https://api.openai.com",
        openai_model="gpt-4o-mini",
    )
    patch_body = SettingsPatch(ai=AiSettingsPatch(openai_base_url="not-a-url"))
    with pytest.raises(SettingsValidationError, match="api base url"):
        update_settings(patch_body)
