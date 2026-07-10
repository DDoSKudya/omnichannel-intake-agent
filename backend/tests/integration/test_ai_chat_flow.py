import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.requires_db

VOICE_SLOT_REPLIES = (
    "Anna",
    "+38269123456",
    "My device is not connecting",
    "tomorrow morning",
    "no",
)
STEP_AFTER_REPLY = ("ask_contact", "ask_issue", "ask_callback", "ask_optional_offer", None)


def test_voice_session_happy_path(client: TestClient) -> None:
    create_response = client.post("/api/v1/ai-chat/sessions")
    assert create_response.status_code == 201
    created = create_response.json()
    session_id = created["session_id"]
    assert created["status"] == "active"
    assert created["step"] == "ask_name"
    assert created["bot_message"].strip()

    for message, expected_step in zip(VOICE_SLOT_REPLIES, STEP_AFTER_REPLY, strict=True):
        reply_response = client.post(
            f"/api/v1/ai-chat/sessions/{session_id}/reply",
            data={"message": message},
        )
        assert reply_response.status_code == 200
        payload = reply_response.json()

        if expected_step is None:
            assert payload["done"] is True
            assert payload["status"] == "pending_confirm"
            assert payload["intake_preview"] is not None
            intake_preview = payload["intake_preview"]
            assert intake_preview["channel"] == "voice"
            assert intake_preview["summary"].strip()
            assert intake_preview["details"]["customer_name"] == "Anna"
            assert intake_preview["details"]["contact"] == "+38269123456"
            assert payload["intake_request"] is None
        else:
            assert payload["done"] is False
            assert payload["status"] == "active"
            assert payload["step"] == expected_step
            assert payload["bot_message"].strip()

    detail_response = client.get(f"/api/v1/ai-chat/sessions/{session_id}")
    assert detail_response.status_code == 200
    detail = detail_response.json()
    assert detail["status"] == "pending_confirm"
    assert detail["current_step"] == "done"
    assert detail["collected_data"]["customer_name"] == "Anna"
    assert detail["intake_preview"] is not None
    assert len(detail["turns"]) == 10

    confirm_response = client.post(f"/api/v1/ai-chat/sessions/{session_id}/confirm")
    assert confirm_response.status_code == 200
    confirmed = confirm_response.json()
    assert confirmed["status"] == "completed"
    intake_request = confirmed["intake_request"]
    assert intake_request["channel"] == "voice"
    assert intake_request["voice_session_id"] == session_id
    assert intake_request["summary"].strip()
    assert intake_request["details"]["customer_name"] == "Anna"
    assert intake_request["details"]["contact"] == "+38269123456"
    assert len(intake_request["voice_turns"]) == 11

    completed_detail = client.get(f"/api/v1/ai-chat/sessions/{session_id}")
    assert completed_detail.status_code == 200
    completed = completed_detail.json()
    assert completed["status"] == "completed"
    assert len(completed["turns"]) == 11
    acceptance_turn = completed["turns"][-1]
    assert acceptance_turn["role"] == "bot"
    assert str(intake_request["id"]) in acceptance_turn["message"]

    request_response = client.get(f"/api/v1/requests/{intake_request['id']}")
    assert request_response.status_code == 200
    assert request_response.json()["channel"] == "voice"

    reply_after_confirm = client.post(
        f"/api/v1/ai-chat/sessions/{session_id}/reply",
        data={"message": "again"},
    )
    assert reply_after_confirm.status_code == 409


def test_voice_reply_returns_404_for_unknown_session(client: TestClient) -> None:
    response = client.post(
        "/api/v1/ai-chat/sessions/00000000-0000-0000-0000-000000000001/reply",
        data={"message": "Anna"},
    )
    assert response.status_code == 404


def test_voice_reply_returns_409_for_completed_session(client: TestClient) -> None:
    create_response = client.post("/api/v1/ai-chat/sessions")
    session_id = create_response.json()["session_id"]

    for message in VOICE_SLOT_REPLIES:
        client.post(
            f"/api/v1/ai-chat/sessions/{session_id}/reply",
            data={"message": message},
        )

    client.post(f"/api/v1/ai-chat/sessions/{session_id}/confirm")

    response = client.post(
        f"/api/v1/ai-chat/sessions/{session_id}/reply",
        data={"message": "again"},
    )
    assert response.status_code == 409


def test_voice_reply_rejects_empty_message(client: TestClient) -> None:
    create_response = client.post("/api/v1/ai-chat/sessions")
    session_id = create_response.json()["session_id"]

    response = client.post(
        f"/api/v1/ai-chat/sessions/{session_id}/reply",
        data={"message": "   "},
    )
    assert response.status_code == 422
