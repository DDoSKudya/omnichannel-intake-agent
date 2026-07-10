import pytest

from app.analysis.rule_based import analyze_rule_based
from app.intake.types import CollectedSlots


@pytest.mark.parametrize(
    ("text", "expected_type"),
    [
        ("I was charged twice for my subscription.", "billing"),
        ("My device is not working and won't connect.", "support"),
        ("I want to buy your product and get a price quote.", "sales"),
        ("Hello, I have a general question.", "general"),
    ],
)
def test_rule_based_classifies_request_type(text: str, expected_type: str) -> None:
    result = analyze_rule_based(text, {})

    assert result.request_type == expected_type
    assert result.provider == "rule_based"
    assert result.summary.strip()


@pytest.mark.parametrize(
    ("text", "collected", "expected_contact"),
    [
        (
            "Please call me at +38269123456 about billing.",
            {},
            "+38269123456",
        ),
        (
            "Reach me at ivan@example.com",
            {},
            "ivan@example.com",
        ),
        (
            "",
            {"contact": "+38269111222"},
            "+38269111222",
        ),
    ],
)
def test_rule_based_extracts_contact(
    text: str,
    collected: CollectedSlots,
    expected_contact: str,
) -> None:
    result = analyze_rule_based(text, collected)

    assert result.details.get("contact") == expected_contact


def test_rule_based_marks_billing_as_needs_human() -> None:
    result = analyze_rule_based("Duplicate charge on my invoice", {})

    assert result.needs_human is True


def test_rule_based_summary_in_russian_with_locale() -> None:
    result = analyze_rule_based(
        "",
        {
            "__locale": "ru",
            "issue_description": "Оплатил, но услуга не указана",
            "contact": "+79649150935",
        },
    )

    assert result.summary == (
        "Клиент сообщает: Оплатил, но услуга не указана. Контакт: +79649150935."
    )


def test_rule_based_summary_in_russian_from_cyrillic() -> None:
    result = analyze_rule_based(
        "",
        {
            "issue_description": "Не работает интернет",
            "contact": "+79649150935",
        },
    )

    assert "Клиент сообщает" in result.summary
    assert "Контакт:" in result.summary
    assert "Customer reports" not in result.summary


def test_rule_based_classifies_russian_billing() -> None:
    result = analyze_rule_based("Оплатил дважды за подписку", {})

    assert result.request_type == "billing"


def test_rule_based_uses_collected_voice_slots() -> None:
    result = analyze_rule_based(
        "",
        {
            "customer_name": "Anna",
            "contact": "+38269123456",
            "issue_description": "Device offline",
            "callback_time": "tomorrow morning",
        },
    )

    assert result.details["customer_name"] == "Anna"
    assert result.details["callback_time"] == "tomorrow morning"
    assert "contact" in result.details
