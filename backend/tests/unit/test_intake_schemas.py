from datetime import UTC, datetime
from uuid import UUID

import pytest
from pydantic import ValidationError

from app.intake.schemas import (
    IntakeRequestDetail,
    IntakeResult,
    TextIntakeCreate,
)


def test_intake_result_accepts_valid_payload() -> None:
    result = IntakeResult(
        channel="text",
        request_type="billing",
        summary="Duplicate charge reported.",
        details={"customer_name": "Ivan"},
        needs_human=True,
    )

    assert result.channel == "text"
    assert result.details["customer_name"] == "Ivan"


def test_intake_result_rejects_empty_summary() -> None:
    with pytest.raises(ValidationError):
        IntakeResult(
            channel="text",
            request_type="billing",
            summary="   ",
            needs_human=False,
        )


def test_intake_request_detail_rejects_non_object_details() -> None:
    with pytest.raises(ValidationError):
        IntakeRequestDetail(
            id=UUID("00000000-0000-0000-0000-000000000001"),
            channel="text",
            request_type="billing",
            summary="Summary",
            details=["not", "an", "object"],  # type: ignore[arg-type]
            needs_human=False,
            status="open",
            analysis_provider="rule_based",
            source_payload={},
            created_at=datetime(2026, 7, 9, 12, 0, tzinfo=UTC),
        )


def test_text_intake_create_strips_and_validates() -> None:
    payload = TextIntakeCreate(text="  hello  ")
    assert payload.text == "hello"

    with pytest.raises(ValidationError):
        TextIntakeCreate(text="   ")
