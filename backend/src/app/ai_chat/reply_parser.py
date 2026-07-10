import re

from app.ai_chat.prompts import DialogueLocale
from app.ai_chat.session_locale import session_locale
from app.ai_chat.steps import DialogueStep
from app.intake.types import CollectedSlots

EMAIL_RE = re.compile(r"[\w.+-]+@[\w.-]+\.\w+")
PHONE_RE = re.compile(r"(?:\+?\d[\d\s\-()]{7,}\d)")
WHITESPACE_RE = re.compile(r"\s+")

_SKIP_OPTIONAL_RE = re.compile(
    r"^(?:"
    r"нет|неа|не надо|не нужно|не знаю|пропустить|пропусти|пропуск|"
    r"no|nope|skip|unknown|n/?a|—|-"
    r")\.?$",
    re.IGNORECASE,
)

_DECLINE_OPTIONAL_RE = re.compile(
    r"^(?:"
    r"нет|неа|не надо|не нужно|достаточно|всё|все|хватит|"
    r"no|nope|skip|that'?s all|nothing(?: else)?|enough"
    r")\.?$",
    re.IGNORECASE,
)

_FINISH_INTAKE_RE = re.compile(
    r"^(?:"
    r"готово|достаточно|хватит|можно\s+оформлять|оформляй|всё|все|"
    r"done|enough|finish|prepare|submit|that'?s all"
    r")\.?$",
    re.IGNORECASE,
)

_ACCEPT_OPTIONAL_RE = re.compile(
    r"^(?:"
    r"да|давай|хочу|можно|ок|окей|ага|"
    r"yes|yeah|yep|sure|add|please"
    r")\.?$",
    re.IGNORECASE,
)

_GREETING_PREFIX_RE = re.compile(
    r"^(?:"
    r"привет[!.]?\s*|здравствуйте[!.]?\s*|добрый\s+(?:день|вечер|утро)[!.]?\s*|"
    r"hello[!.]?\s*|hi[!.]?\s*|good\s+(?:morning|afternoon|evening)[!.]?\s*"
    r")+",
    re.IGNORECASE,
)

_FILLER_PREFIX_RE = re.compile(
    r"^(?:"
    r"(?:ну|так|смотрите|слушайте|well|so|okay|ok|um|uh)\s*[,!]?\s*"
    r")+",
    re.IGNORECASE,
)

_NAME_INTRO_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(
        r"(?:меня\s+зовут|моё\s+имя|мое\s+имя|меня\s+звать|я\s+—|я\s+-)\s+"
        r"([А-Яа-яЁёA-Za-z][\w\-']*(?:\s+[А-Яа-яЁёA-Za-z][\w\-']*)?)",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:my\s+name\s+is|i\s+am|i'm|this\s+is|call\s+me|it's)\s+"
        r"([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)",
        re.IGNORECASE,
    ),
    re.compile(
        r"^(?:это|it's)\s+([А-Яа-яЁёA-Za-z][\w\-']*(?:\s+[А-Яа-яЁёA-Za-z][\w\-']*)?)$",
        re.IGNORECASE,
    ),
)

_CONTACT_INTRO_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(
        r"(?:мой\s+(?:номер|телефон|email|почта|контакт)|"
        r"номер|телефон|почта|email|контакт)\s*(?:—|-|:)?\s*"
        r"(.+)$",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:my\s+(?:number|phone|email|contact)|"
        r"(?:phone|number|email|contact))\s*(?:is|:)?\s*(.+)$",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:позвоните|звоните|write\s+to|reach\s+me\s+at)\s+(?:на|at)?\s*(.+)$",
        re.IGNORECASE,
    ),
)

_ISSUE_INTRO_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(
        r"^(?:"
        r"у\s+меня\s+(?:проблема|вопрос|такая\s+проблема|следующая\s+проблема)"
        r"(?:\s+в\s+том,?\s+что|\s+—|:)?\s*"
        r")(.+)$",
        re.IGNORECASE,
    ),
    re.compile(
        r"^(?:"
        r"(?:the\s+)?(?:problem|issue)\s+is"
        r"(?:\s+that)?\s*"
        r")(.+)$",
        re.IGNORECASE,
    ),
    re.compile(r"^(?:дело\s+в\s+том,?\s+что|суть\s+в\s+том,?\s+что)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(?:i\s+have\s+(?:a\s+)?(?:problem|issue)\s+(?:with\s+)?)(.+)$", re.IGNORECASE),
)

_CALLBACK_INTRO_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(
        r"^(?:"
        r"(?:лучше|удобнее|можно|перезвоните|звоните|call(?:\s+me)?)"
        r"(?:\s+мне)?\s*"
        r")(?:в|на|after|at|on)?\s*(.+)$",
        re.IGNORECASE,
    ),
    re.compile(r"^(?:я\s+свободен|i\s+am\s+free|i'm\s+free)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(?:подойдёт|подходит|works\s+for\s+me)\s+(.+)$", re.IGNORECASE),
)

_SIMPLE_NAME_RE = re.compile(
    r"^[А-Яа-яЁёA-Za-z][\w\-']*(?:\s+[А-Яа-яЁёA-Za-z][\w\-']*){0,2}$",
)


def parse_user_reply(
    step: DialogueStep,
    message: str,
    collected: CollectedSlots,
) -> str:
    locale = session_locale(collected)
    cleaned = _normalize(message)
    if not cleaned:
        return cleaned

    parsers = {
        "ask_name": _parse_name,
        "ask_contact": _parse_contact,
        "ask_issue": _parse_issue,
        "ask_callback": _parse_callback,
        "ask_company": _parse_optional_text,
        "ask_city": _parse_optional_text,
        "ask_product": _parse_optional_text,
        "ask_issue_started": _parse_optional_text,
        "ask_account_id": _parse_optional_text,
        "ask_contact_method": _parse_contact_method,
        "ask_urgency": _parse_urgency,
    }
    if step not in parsers:
        return cleaned
    return parsers[step](cleaned, locale)


def wants_optional_details(message: str, locale: DialogueLocale) -> bool:
    return parse_optional_offer_reply(message, locale) == "accept"


def parse_optional_offer_reply(message: str, locale: DialogueLocale) -> str:
    text = _normalize(message)
    if not text:
        return "unknown"
    if _ACCEPT_OPTIONAL_RE.match(text):
        return "accept"
    if _DECLINE_OPTIONAL_RE.match(text):
        return "decline"
    lowered = text.lower()
    if any(token in lowered for token in ("да", "хочу", "добав", "yes", "sure", "add")):
        return "accept"
    if any(token in lowered for token in ("нет", "не надо", "достаточно", "no", "skip", "enough")):
        return "decline"
    if locale == "en" and "optional" in lowered:
        return "accept"
    return "unknown"


def wants_finish_intake(message: str, locale: DialogueLocale) -> bool:
    text = _normalize(message)
    if not text:
        return False
    if _FINISH_INTAKE_RE.match(text):
        return True
    lowered = text.lower()
    finish_tokens = (
        "готово",
        "достаточно",
        "хватит",
        "оформля",
        "можно оформ",
        "черновик",
        "finish",
        "enough",
        "prepare",
        "submit",
        "that's all",
    )
    return any(token in lowered for token in finish_tokens)


def is_skip_optional(value: str) -> bool:
    return not value.strip() or bool(_SKIP_OPTIONAL_RE.match(value.strip()))


def _normalize(message: str) -> str:
    text = WHITESPACE_RE.sub(" ", message.strip())
    text = _GREETING_PREFIX_RE.sub("", text).strip()
    text = _FILLER_PREFIX_RE.sub("", text).strip()
    return text


def _parse_name(text: str, locale: DialogueLocale) -> str:
    for pattern in _NAME_INTRO_PATTERNS:
        if match := pattern.search(text):
            return _title_name(match.group(1))

    if _SIMPLE_NAME_RE.match(text) and len(text.split()) <= 3:
        return _title_name(text)

    if locale == "ru" and (match := re.search(r"я\s+([А-Яа-яЁё][\w\-']+)", text, re.IGNORECASE)):
        return _title_name(match.group(1))

    return _title_name(text)


def _compact_phone(value: str) -> str:
    return re.sub(r"\D", "", value)


def _parse_contact(text: str, _locale: DialogueLocale) -> str:
    if email := EMAIL_RE.search(text):
        return email.group(0)

    if phone := PHONE_RE.search(text):
        return _compact_phone(phone.group(0))

    for pattern in _CONTACT_INTRO_PATTERNS:
        if match := pattern.search(text):
            candidate = match.group(1).strip()
            if email := EMAIL_RE.search(candidate):
                return email.group(0)
            if phone := PHONE_RE.search(candidate):
                return _compact_phone(phone.group(0))
            return candidate.rstrip(".,;")

    return text.rstrip(".,;")


def _parse_issue(text: str, _locale: DialogueLocale) -> str:
    for pattern in _ISSUE_INTRO_PATTERNS:
        if match := pattern.search(text):
            return match.group(1).strip().rstrip(".")

    stripped = re.sub(
        r"^(?:"
        r"хочу\s+сказать,?\s+что|"
        r"короче|"
        r"в\s+общем|"
        r"basically|"
        r"just\s+to\s+let\s+you\s+know"
        r")\s*[,:-]?\s*",
        "",
        text,
        flags=re.IGNORECASE,
    )
    return stripped.strip().rstrip(".")


def _parse_callback(text: str, _locale: DialogueLocale) -> str:
    for pattern in _CALLBACK_INTRO_PATTERNS:
        if match := pattern.search(text):
            return match.group(1).strip().rstrip(".")

    time_only = re.sub(
        r"^(?:"
        r"в|на|около|после|до|к|around|about|after|before|at|on"
        r")\s+",
        "",
        text,
        flags=re.IGNORECASE,
    )
    return time_only.strip().rstrip(".")


def _title_name(value: str) -> str:
    parts = value.strip().split()
    return " ".join(part[:1].upper() + part[1:] if part else part for part in parts)


def _parse_optional_text(text: str, _locale: DialogueLocale) -> str:
    if is_skip_optional(text):
        return ""
    return text.rstrip(".,;")


def _parse_contact_method(text: str, _locale: DialogueLocale) -> str:
    if is_skip_optional(text):
        return ""
    lowered = text.lower()
    if any(token in lowered for token in ("phone", "телефон", "звон", "call")):
        return "phone"
    if any(token in lowered for token in ("email", "почт", "mail", "e-mail")):
        return "email"
    messenger_tokens = ("messenger", "мессендж", "telegram", "whatsapp", "viber")
    if any(token in lowered for token in messenger_tokens):
        return "messenger"
    if any(token in lowered for token in ("any", "люб", "без разниц", "doesn't matter")):
        return "any"
    return text.rstrip(".,;")


def _parse_urgency(text: str, _locale: DialogueLocale) -> str:
    if is_skip_optional(text):
        return ""
    lowered = text.lower()
    if any(token in lowered for token in ("urgent", "сроч", "asap", "быстр")):
        return "urgent"
    if any(token in lowered for token in ("normal", "обыч", "не сроч")):
        return "normal"
    return text.rstrip(".,;")
