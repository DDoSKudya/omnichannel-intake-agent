import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.requires_db


def test_get_settings_returns_defaults(client: TestClient) -> None:
    response = client.get("/api/v1/settings")
    assert response.status_code == 200
    payload = response.json()
    assert payload["ai"]["provider"] == "rule_based"
    assert payload["ai"]["fallback_to_rule_based"] is True
    assert "ollama_available" in payload["ai"]
    assert "ollama_model_loaded" in payload["ai"]
    assert "ollama_error" in payload["ai"]
    assert "openai_available" in payload["ai"]
    assert "openai_error" in payload["ai"]
    assert "openai_base_url" in payload["ai"]
    assert payload["ai"]["openai_base_url"] == "https://api.openai.com"
    assert payload["ai"]["openai_available"] is False
    assert payload["ai"]["openai_error"] is None
    assert "tts" not in payload


def test_patch_settings_updates_provider(client: TestClient) -> None:
    response = client.patch(
        "/api/v1/settings",
        json={"ai": {"provider": "rule_based", "fallback_to_rule_based": False}},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["ai"]["provider"] == "rule_based"
    assert payload["ai"]["fallback_to_rule_based"] is False


def test_test_ai_uses_rule_based(client: TestClient) -> None:
    response = client.post(
        "/api/v1/settings/test-ai",
        json={"text": "I was charged twice for my subscription."},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["provider"] == "rule_based"
    assert payload["request_type"] == "billing"
    assert payload["summary"].strip()
