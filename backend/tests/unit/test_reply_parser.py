import pytest

from app.ai_chat.reply_parser import parse_optional_offer_reply, parse_user_reply
from app.ai_chat.session_locale import with_session_locale


def _collected(locale: str = "ru") -> dict[str, str]:
    return with_session_locale({}, locale)  # type: ignore[arg-type]


def test_parse_name_from_russian_intro() -> None:
    result = parse_user_reply("ask_name", "Привет, меня зовут Игорь", _collected())
    assert result == "Игорь"


def test_parse_name_from_english_intro() -> None:
    result = parse_user_reply("ask_name", "Hello, my name is Anna Smith", _collected("en"))
    assert result == "Anna Smith"


def test_parse_name_from_single_word() -> None:
    result = parse_user_reply("ask_name", "Иван", _collected())
    assert result == "Иван"


def test_parse_contact_prefers_phone() -> None:
    result = parse_user_reply(
        "ask_contact",
        "Мой номер +382 69 123 456",
        _collected(),
    )
    assert result == "38269123456"


def test_parse_contact_prefers_email() -> None:
    result = parse_user_reply(
        "ask_contact",
        "Пишите на anna@example.com",
        _collected(),
    )
    assert result == "anna@example.com"


def test_parse_issue_strips_problem_prefix() -> None:
    result = parse_user_reply(
        "ask_issue",
        "У меня проблема в том, что устройство не подключается",
        _collected(),
    )
    assert result == "устройство не подключается"


def test_parse_callback_strips_call_prefix() -> None:
    result = parse_user_reply(
        "ask_callback",
        "Лучше перезвоните завтра утром",
        _collected(),
    )
    assert "завтра утром" in result


@pytest.mark.parametrize(
    ("message", "locale", "expected"),
    [
        pytest.param("", "ru", "unknown", id="empty-unknown"),
        pytest.param("да", "ru", "accept", id="ru-accept"),
        pytest.param("нет", "ru", "decline", id="ru-decline"),
        pytest.param("yes", "en", "accept", id="en-accept"),
        pytest.param("nope", "en", "decline", id="en-decline"),
        pytest.param("maybe later", "en", "unknown", id="ambiguous-unknown"),
    ],
)
def test_parse_optional_offer_reply_equivalence_classes(
    message: str,
    locale: str,
    expected: str,
) -> None:
    assert parse_optional_offer_reply(message, locale) == expected  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("step", "message", "expected"),
    [
        pytest.param("ask_name", "", "", id="empty-name"),
        pytest.param("ask_name", "   ", "", id="whitespace-name"),
    ],
)
def test_parse_user_reply_empty_input(step: str, message: str, expected: str) -> None:
    assert parse_user_reply(step, message, _collected()) == expected  # type: ignore[arg-type]
