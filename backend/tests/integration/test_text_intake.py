import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.requires_db


def test_text_intake_create_list_and_get(client: TestClient) -> None:
    response = client.post(
        "/api/v1/intake/text",
        json={"text": "I was charged twice for my subscription. Call me at +38269123456."},
    )

    assert response.status_code == 201
    created = response.json()
    assert created["channel"] == "text"
    assert created["request_type"] == "billing"
    assert created["needs_human"] is True
    assert created["summary"].strip()
    assert created["analysis_provider"] == "rule_based"
    assert created["source_payload"]["raw_text"].startswith("I was charged twice")

    request_id = created["id"]

    detail_response = client.get(f"/api/v1/requests/{request_id}")
    assert detail_response.status_code == 200
    detail = detail_response.json()
    assert detail["id"] == request_id
    assert detail["channel"] == "text"

    list_response = client.get("/api/v1/requests", params={"channel": "text"})
    assert list_response.status_code == 200
    listed_ids = [item["id"] for item in list_response.json()]
    assert request_id in listed_ids


def test_text_intake_rejects_empty_text(client: TestClient) -> None:
    response = client.post("/api/v1/intake/text", json={"text": "   "})
    assert response.status_code == 422


def test_get_request_returns_404_for_unknown_id(client: TestClient) -> None:
    response = client.get("/api/v1/requests/00000000-0000-0000-0000-000000000001")
    assert response.status_code == 404
