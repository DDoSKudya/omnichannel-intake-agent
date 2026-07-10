from unittest.mock import MagicMock, patch

import httpx
import pytest

from app.analysis.health import clear_openai_probe_cache, probe_openai

BASE_URL = "https://api.example.com"


def setup_function() -> None:
    clear_openai_probe_cache()


def test_probe_openai_empty_key() -> None:
    available, error = probe_openai(BASE_URL, "  ")
    assert available is False
    assert error is None


@patch("app.analysis.health.httpx.get")
def test_probe_openai_success(mock_get: MagicMock) -> None:
    mock_get.return_value = MagicMock(status_code=200)

    available, error = probe_openai(BASE_URL, "sk-test")

    assert available is True
    assert error is None
    mock_get.assert_called_once_with(
        f"{BASE_URL}/v1/models",
        headers={"Authorization": "Bearer sk-test"},
        timeout=8.0,
    )


@patch("app.analysis.health.httpx.get")
def test_probe_openai_invalid_key(mock_get: MagicMock) -> None:
    mock_get.return_value = MagicMock(status_code=401)

    available, error = probe_openai(BASE_URL, "sk-bad")

    assert available is False
    assert error == "api key is invalid or expired"


@patch("app.analysis.health.httpx.get")
def test_probe_openai_unreachable(mock_get: MagicMock) -> None:
    mock_get.side_effect = httpx.ConnectError("connection refused")

    available, error = probe_openai(BASE_URL, "sk-test")

    assert available is False
    assert error == "api is unreachable"


@patch("app.analysis.health.httpx.get")
def test_probe_openai_uses_cache(mock_get: MagicMock) -> None:
    mock_get.return_value = MagicMock(status_code=200)

    probe_openai(BASE_URL, "sk-cached")
    probe_openai(BASE_URL, "sk-cached")

    mock_get.assert_called_once()


@pytest.mark.parametrize(
    ("status_code", "available", "error"),
    [
        pytest.param(200, True, None, id="http-ok"),
        pytest.param(401, False, "api key is invalid or expired", id="http-unauthorized"),
        pytest.param(429, False, "api quota exceeded or rate limited", id="http-rate-limited"),
        pytest.param(503, False, "api returned status 503", id="http-other"),
    ],
)
@patch("app.analysis.health.httpx.get")
def test_probe_openai_http_status_classes(
    mock_get: MagicMock,
    status_code: int,
    available: bool,
    error: str | None,
) -> None:
    mock_get.return_value = MagicMock(status_code=status_code)

    result_available, result_error = probe_openai(BASE_URL, "sk-test")

    assert result_available is available
    assert result_error == error
