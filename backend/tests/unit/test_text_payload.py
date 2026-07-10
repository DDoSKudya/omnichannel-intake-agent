from app.text_channel.payload import build_text_collected, build_text_raw


def test_build_text_collected_skips_empty_fields() -> None:
    collected = build_text_collected(
        customer_name="Anna",
        contact="+123",
        issue_description="Device offline",
        product_or_service="Smart hub",
        urgency="urgent",
    )

    assert collected == {
        "customer_name": "Anna",
        "contact": "+123",
        "issue_description": "Device offline",
        "product_or_service": "Smart hub",
        "urgency": "urgent",
    }


def test_build_text_raw_joins_issue_and_notes() -> None:
    raw = build_text_raw(
        issue_description="Billing issue",
        notes="Customer is upset",
        legacy_text="",
    )

    assert raw == "Billing issue\n\nCustomer is upset"
