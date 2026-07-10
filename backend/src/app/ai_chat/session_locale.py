from app.ai_chat.prompts import DialogueLocale, parse_locale
from app.intake.locale import LOCALE_KEY, resolve_analysis_locale
from app.intake.types import CollectedSlots


def session_locale(collected: CollectedSlots) -> DialogueLocale:
    raw = collected.get(LOCALE_KEY, "").strip()
    if raw:
        return parse_locale(raw)
    return resolve_analysis_locale(collected)


def with_session_locale(collected: CollectedSlots, locale: DialogueLocale) -> CollectedSlots:
    return {**collected, LOCALE_KEY: locale}
