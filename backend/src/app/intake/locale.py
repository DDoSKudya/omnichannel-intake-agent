import re
from typing import Literal

from app.intake.types import CollectedSlots

LOCALE_KEY = "__locale"
AnalysisLocale = Literal["en", "ru"]

_CYRILLIC_RE = re.compile(r"[\u0400-\u04FF]")


def resolve_analysis_locale(collected: CollectedSlots, *texts: str) -> AnalysisLocale:
    raw = collected.get(LOCALE_KEY, "").strip().lower()
    if raw.startswith("ru"):
        return "ru"
    if raw.startswith("en"):
        return "en"

    corpus = " ".join(texts) + " " + " ".join(collected.values())
    if _CYRILLIC_RE.search(corpus):
        return "ru"
    return "en"


def with_locale(collected: CollectedSlots, locale: str) -> CollectedSlots:
    normalized = locale.strip().lower()
    value: AnalysisLocale = "ru" if normalized.startswith("ru") else "en"
    return {**collected, LOCALE_KEY: value}
