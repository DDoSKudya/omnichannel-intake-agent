from unittest.mock import MagicMock, patch

import pytest

from app.analysis.ollama_runtime import (
    ensure_ollama_model_loaded,
    is_model_loaded_in_memory,
    sync_ollama_for_provider,
    unload_ollama_model,
)


@patch("app.analysis.ollama_runtime._list_loaded_models", return_value=["llama3.2:1b"])
@patch("app.analysis.ollama_runtime.check_ollama_available", return_value=True)
def test_is_model_loaded_in_memory(_mock_available: MagicMock, _mock_list: MagicMock) -> None:
    assert is_model_loaded_in_memory("http://ollama:11434", "llama3.2:1b") is True


@patch("app.analysis.ollama_runtime.check_ollama_available", return_value=True)
@patch("app.analysis.ollama_runtime.unload_ollama_model")
@patch("app.analysis.ollama_runtime.schedule_ollama_model_load")
def test_sync_loads_on_switch_to_ollama(
    mock_schedule: MagicMock,
    mock_unload: MagicMock,
    _mock_available: MagicMock,
) -> None:
    sync_ollama_for_provider(
        previous_provider="rule_based",
        current_provider="ollama",
        base_url="http://ollama:11434",
        model="llama3.2:1b",
    )
    mock_schedule.assert_called_once_with("http://ollama:11434", "llama3.2:1b")
    mock_unload.assert_not_called()


@patch("app.analysis.ollama_runtime.check_ollama_available", return_value=True)
@patch("app.analysis.ollama_runtime.unload_ollama_model")
@patch("app.analysis.ollama_runtime.schedule_ollama_model_load")
def test_sync_unloads_on_switch_from_ollama(
    mock_schedule: MagicMock,
    mock_unload: MagicMock,
    _mock_available: MagicMock,
) -> None:
    sync_ollama_for_provider(
        previous_provider="ollama",
        current_provider="rule_based",
        base_url="http://ollama:11434",
        model="llama3.2:1b",
    )
    mock_unload.assert_called_once_with("http://ollama:11434", "llama3.2:1b")
    mock_schedule.assert_not_called()


@patch("app.analysis.ollama_runtime._warm_model")
@patch("app.analysis.ollama_runtime._model_on_disk", return_value=True)
@patch("app.analysis.ollama_runtime.is_model_loaded_in_memory", return_value=False)
@patch("app.analysis.ollama_runtime.check_ollama_available", return_value=True)
def test_ensure_warms_when_on_disk_only(
    _mock_available: MagicMock,
    _mock_loaded: MagicMock,
    _mock_disk: MagicMock,
    mock_warm: MagicMock,
) -> None:
    ensure_ollama_model_loaded("http://ollama:11434", "llama3.2:1b")
    mock_warm.assert_called_once()


@patch("app.analysis.ollama_runtime.is_model_loaded_in_memory", return_value=False)
@patch("app.analysis.ollama_runtime.check_ollama_available", return_value=False)
def test_unload_skips_when_server_down(
    _mock_available: MagicMock,
    _mock_loaded: MagicMock,
) -> None:
    unload_ollama_model("http://ollama:11434", "llama3.2:1b")
