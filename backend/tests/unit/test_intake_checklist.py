from app.ai_chat.intake_checklist import (
    all_required_collected,
    format_intake_status,
    merge_intake_slots,
    missing_required_slots,
)
from app.ai_chat.session_locale import with_session_locale


def test_missing_required_slots() -> None:
    collected = with_session_locale({"customer_name": "Anna"}, "en")
    missing = missing_required_slots(collected)
    assert "customer_name" not in missing
    assert "contact" in missing
    assert "issue_description" in missing


def test_all_required_collected() -> None:
    collected = {
        "customer_name": "Anna",
        "contact": "+38269123456",
        "issue_description": "Router offline",
        "callback_time": "tomorrow morning",
    }
    assert all_required_collected(collected) is True


def test_merge_intake_slots_keeps_existing_and_fills_gaps() -> None:
    base = {"customer_name": "Anna", "contact": ""}
    update = {"contact": "+123", "issue_description": "Billing"}
    merged = merge_intake_slots(base, update)
    assert merged["customer_name"] == "Anna"
    assert merged["contact"] == "+123"
    assert merged["issue_description"] == "Billing"


def test_format_intake_status_lists_missing_required() -> None:
    text = format_intake_status(with_session_locale({}, "en"), "en")
    assert "Still required" in text
    assert "customer name" in text
