import pytest

from app.ai_chat.prompts import parse_locale
from app.intake.types import sanitize_intake_details


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        pytest.param(42, {}, id="invalid-type-int"),
        pytest.param([], {}, id="invalid-type-list"),
        pytest.param({"customer_name": "Anna"}, {"customer_name": "Anna"}, id="valid-string"),
        pytest.param({"customer_name": "  Anna  "}, {"customer_name": "Anna"}, id="trimmed-string"),
        pytest.param({"customer_name": ""}, {}, id="empty-string"),
        pytest.param({"customer_name": "   "}, {}, id="whitespace-only"),
        pytest.param({"customer_name": None}, {}, id="null-value"),
        pytest.param(
            {"missing_fields": [" contact ", "", 1, "issue"]},
            {"missing_fields": ["contact", "issue"]},
            id="missing-fields-mixed-list",
        ),
        pytest.param({"missing_fields": []}, {}, id="missing-fields-empty-list"),
        pytest.param({"missing_fields": "not-a-list"}, {}, id="missing-fields-wrong-type"),
    ],
)
def test_sanitize_intake_details_equivalence_classes(raw: object, expected: dict) -> None:
    assert sanitize_intake_details(raw) == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        pytest.param(None, "en", id="none-defaults-en"),
        pytest.param("", "en", id="empty-defaults-en"),
        pytest.param("ru", "ru", id="ru-valid"),
        pytest.param("RU-UA", "ru", id="ru-prefix-case"),
        pytest.param("en", "en", id="en-valid"),
        pytest.param("english", "en", id="non-ru-fallback-en"),
        pytest.param("fr", "en", id="unknown-locale-fallback-en"),
    ],
)
def test_parse_locale_equivalence_classes(value: str | None, expected: str) -> None:
    assert parse_locale(value) == expected
