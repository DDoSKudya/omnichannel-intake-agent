from app.ai_chat.intake_checklist import intake_slots_only
from app.ai_chat.local_slot_sync import sync_intake_slots_locally
from app.ai_chat.session_locale import with_session_locale


def test_sync_intake_slots_locally_fills_name_and_contact() -> None:
    transcript = (
        "Assistant: May I have your name?\n"
        "Specialist: My name is Anna\n"
        "Assistant: How can we reach you?\n"
        "Specialist: +38269123456"
    )
    collected = sync_intake_slots_locally(transcript, with_session_locale({}, "en"))
    assert collected["customer_name"] == "Anna"
    assert collected["contact"] == "38269123456"


def test_sync_intake_slots_locally_preserves_existing() -> None:
    base = with_session_locale({"customer_name": "Anna"}, "en")
    transcript = (
        "Specialist: Anna\n"
        "Specialist: +38269123456"
    )
    collected = sync_intake_slots_locally(transcript, base)
    assert collected["customer_name"] == "Anna"
    assert collected["contact"] == "38269123456"


def test_sync_does_not_copy_name_into_optional_fields() -> None:
    transcript = (
        "Assistant: имя?\n"
        "Specialist: Игорь\n"
        "Assistant: контакт?\n"
        "Specialist: email\n"
        "Assistant: проблема?\n"
        "Specialist: нет интернета\n"
        "Assistant: звонок?\n"
        "Specialist: любой момент\n"
        "Assistant: доп. поля?\n"
        "Specialist: нет"
    )
    collected = sync_intake_slots_locally(transcript, with_session_locale({}, "ru"))
    assert collected["customer_name"] == "Игорь"
    assert collected["contact"] == "email"
    assert collected["issue_description"] == "нет интернета"
    assert collected["callback_time"] == "любой момент"
    assert "company_name" not in collected
    assert "city_or_region" not in collected
    assert "preferred_contact_method" not in collected
    assert "account_or_order_id" not in collected


def test_intake_slots_only_drops_echo_optional_values() -> None:
    slots = intake_slots_only(
        {
            "customer_name": "Игорь",
            "company_name": "Игорь",
            "contact": "email",
        }
    )
    assert slots["customer_name"] == "Игорь"
    assert "company_name" not in slots
    assert slots["contact"] == "email"
