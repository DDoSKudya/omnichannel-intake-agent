from typing import Literal

from app.intake.locale import AnalysisLocale

DialogueLocale = AnalysisLocale
DialogueTopic = Literal["general", "billing", "support", "sales", "unknown"]

_TOPIC_RULES: tuple[tuple[tuple[str, ...], DialogueTopic], ...] = (
    (
        (
            "billing",
            "charge",
            "charged",
            "payment",
            "invoice",
            "refund",
            "duplicate",
            "оплат",
            "списал",
            "списание",
            "платеж",
            "счет",
            "счёт",
            "возврат",
            "дважды",
            "деньги",
        ),
        "billing",
    ),
    (
        (
            "broken",
            "not working",
            "doesn't work",
            "issue",
            "problem",
            "device",
            "error",
            "connect",
            "не работает",
            "сломан",
            "ошибка",
            "проблем",
            "устройств",
            "подключ",
            "зависает",
            "сбой",
        ),
        "support",
    ),
    (
        (
            "buy",
            "purchase",
            "price",
            "quote",
            "sales",
            "subscription",
            "купить",
            "цен",
            "тариф",
            "подписк",
            "продаж",
            "стоимость",
        ),
        "sales",
    ),
)

_STEP_PROMPTS: dict[DialogueLocale, dict[str, dict[DialogueTopic, tuple[str, ...]]]] = {
    "en": {
        "ask_name": {
            "general": (
                "Hi. I'll help you file a support ticket. What is the customer's name?",
                "Let's start a new request. Please tell me the client's name.",
                "Ready when you are — who is the customer for this ticket?",
            ),
            "billing": (
                "I'll help log a billing case. What is the customer's name?",
                "For a payment-related ticket, start with the client's name.",
            ),
            "support": (
                "I'll capture the technical issue for the team. What is the customer's name?",
                "Let's document the support case. Who is the affected client?",
            ),
            "sales": (
                "I'll pass this to sales. What is the prospective customer's name?",
                "For a sales inquiry, who is the client we should contact?",
            ),
            "unknown": ("What is the customer's name for this ticket?",),
        },
        "ask_contact": {
            "general": (
                "Thanks. How can we reach {name} — phone or email?",
                "Got it. What is the best phone number or email for {name}?",
                "Please share a contact for {name} — phone or email.",
            ),
            "billing": (
                "For billing follow-up on {name}, what phone or email should we use?",
                "Which contact is tied to {name}'s account?",
            ),
            "support": (
                "What number or email should support use for updates on {name}'s case?",
                "Share the best contact for {name} in case we need to troubleshoot.",
            ),
            "sales": (
                "Where can our sales team reach {name}?",
                "Please leave a phone or email for {name}.",
            ),
            "unknown": ("How can we contact {name}?",),
        },
        "ask_issue": {
            "general": (
                "Briefly describe the customer's request or problem.",
                "What does the client need help with?",
                "Summarize the issue in a few words.",
            ),
            "billing": (
                "Describe the billing issue — charges, invoices, or refunds.",
                "What payment or subscription problem is the customer experiencing?",
                "Which billing detail should the team review first?",
            ),
            "support": (
                "What is wrong with the customer's device or service?",
                "Describe the error or connection problem.",
                "What symptoms is the client seeing?",
            ),
            "sales": (
                "What product or plan is the customer interested in?",
                "What would the client like to buy or learn about?",
            ),
            "unknown": ("Please describe the customer's issue briefly.",),
        },
        "ask_callback": {
            "general": (
                "When is a good time to call {name} back?",
                "What time window works for a callback to the client?",
                "When should the team follow up with {name}?",
            ),
            "billing": (
                "When can billing call {name} about this charge?",
                "What time suits a payment follow-up for the client?",
            ),
            "support": (
                "When can support call {name} to troubleshoot?",
                "What time works for a technical follow-up with the client?",
            ),
            "sales": (
                "When should sales call {name} about pricing?",
                "What time is best for a product consultation with the client?",
            ),
            "unknown": ("When should we call the customer back?",),
        },
    },
    "ru": {
        "ask_name": {
            "general": (
                "Здравствуйте. Помогу оформить заявку. Как зовут клиента?",
                "Начнём новую заявку — укажите имя клиента.",
                "Готов записать обращение. Как зовут клиента по этому кейсу?",
            ),
            "billing": (
                "Зафиксирую вопрос по оплате. Как зовут клиента?",
                "Для биллинговой заявки начнём с имени клиента.",
            ),
            "support": (
                "Запишу техническую проблему для команды. Как зовут клиента?",
                "Оформим обращение в поддержку — имя клиента?",
            ),
            "sales": (
                "Передам запрос в продажи. Как зовут потенциального клиента?",
                "Для заявки в отдел продаж — имя клиента?",
            ),
            "unknown": ("Как зовут клиента по этой заявке?",),
        },
        "ask_contact": {
            "general": (
                "Спасибо. Как связаться с {name} — телефон или email?",
                "Укажите номер телефона или email клиента {name}.",
                "Оставьте контакт для {name}, по которому можно перезвонить.",
            ),
            "billing": (
                "Для вопроса по оплате укажите контакт {name}, привязанный к аккаунту.",
                "Какой телефон или email использовать для {name}?",
            ),
            "support": (
                "Какой номер или email указать для связи по проблеме {name}?",
                "Оставьте контакт клиента {name} на случай уточнений от поддержки.",
            ),
            "sales": (
                "Куда может позвонить менеджер, чтобы связаться с {name}?",
                "Укажите телефон или email клиента {name}.",
            ),
            "unknown": ("Как связаться с клиентом {name}?",),
        },
        "ask_issue": {
            "general": (
                "Кратко опишите суть обращения клиента.",
                "С чем клиенту нужна помощь?",
                "В нескольких словах — что произошло или что требуется?",
            ),
            "billing": (
                "Опишите вопрос по оплате — списание, счёт или возврат.",
                "Какая проблема с платежом или подпиской у клиента?",
                "Что в биллинге нужно проверить в первую очередь?",
            ),
            "support": (
                "Что именно не работает у клиента — устройство или сервис?",
                "Опишите ошибку или проблему с подключением.",
                "Какие симптомы наблюдает клиент?",
            ),
            "sales": (
                "Какой продукт или тариф интересует клиента?",
                "Что клиент хочет купить или узнать?",
            ),
            "unknown": ("Кратко опишите проблему клиента.",),
        },
        "ask_callback": {
            "general": (
                "Когда удобно перезвонить клиенту {name}?",
                "В какое время лучше связаться с {name}?",
                "Когда команде сделать обратный звонок {name}?",
            ),
            "billing": (
                "Когда биллинг может перезвонить {name} по этому списанию?",
                "В какое время удобен звонок клиенту по вопросу оплаты?",
            ),
            "support": (
                "Когда поддержка может перезвонить {name} по этой проблеме?",
                "В какое время удобен технический звонок клиенту?",
            ),
            "sales": (
                "Когда менеджер может позвонить {name} по ценам?",
                "В какое время удобна консультация для клиента?",
            ),
            "unknown": ("Когда перезвонить клиенту?",),
        },
    },
}


def parse_locale(value: str | None) -> DialogueLocale:
    if value and value.lower().startswith("ru"):
        return "ru"
    return "en"


def detect_topic(text: str) -> DialogueTopic:
    lowered = text.lower()
    for keywords, topic in _TOPIC_RULES:
        if any(keyword in lowered for keyword in keywords):
            return topic
    return "general" if lowered.strip() else "unknown"


def pick_prompt(
    step: str,
    *,
    locale: DialogueLocale,
    topic: DialogueTopic,
    seed: str,
    name: str | None = None,
) -> str:
    by_step = _STEP_PROMPTS[locale].get(step) or _STEP_PROMPTS["en"][step]
    variants = by_step.get(topic) or by_step["general"]
    if not variants:
        return ""
    index = sum(ord(char) for char in seed) % len(variants)
    prompt = variants[index]
    if name and "{name}" in prompt:
        return prompt.format(name=name)
    return prompt.replace(", {name}", "").replace("{name}", "").strip()


def prepare_review_message(locale: DialogueLocale) -> str:
    if locale == "ru":
        return "Черновик заявки готов. Проверьте данные перед отправкой."
    return "The ticket draft is ready. Please review the details before submitting."


def resume_after_preview_message(locale: DialogueLocale) -> str:
    if locale == "ru":
        return "Хорошо, продолжим. Что ещё нужно уточнить или добавить?"
    return "Sure, let's continue. What else should we clarify or add?"


def confirmation_message(locale: DialogueLocale, request_id: str) -> str:
    if locale == "ru":
        return (
            f"Заявка принята. Номер обращения: {request_id}. "
            "Ожидайте обратной связи от нашей команды."
        )
    return f"Your request has been accepted. Reference ID: {request_id}. Please await our response."


def attachment_turn_message(filenames: list[str], locale: DialogueLocale) -> str:
    names = ", ".join(filenames)
    if locale == "ru":
        return f"Вложение: {names}"
    return f"Attachment: {names}"


def attachment_only_nudge(locale: DialogueLocale) -> str:
    if locale == "ru":
        return "Файл получен. Пожалуйста, ответьте текстом на текущий вопрос."
    return "File received. Please also reply in text to the current question."


_OPTIONAL_OFFER: dict[DialogueLocale, str] = {
    "en": (
        "Required fields are recorded. Would you like to add optional details "
        "(company, city, product, urgency, account ID)? "
        "Reply yes or no."
    ),
    "ru": (
        "Обязательные данные записаны. Хотите добавить необязательные детали "
        "(компания, город, продукт, срочность, ID аккаунта)? "
        "Ответьте «да» или «нет»."
    ),
}

_OPTIONAL_STEP_PROMPTS: dict[DialogueLocale, dict[str, str]] = {
    "en": {
        "ask_company": (
            "What company or organization is the customer from? Say skip if not applicable."
        ),
        "ask_city": "Which city or region is the customer in? Say skip if unknown.",
        "ask_contact_method": (
            "How should we contact the customer — phone, email, messenger, or any? "
            "Say skip to keep the current contact."
        ),
        "ask_product": "Which product or service is affected? Say skip if unsure.",
        "ask_urgency": (
            "Is this normal or urgent for the customer? Say skip if it does not matter."
        ),
        "ask_issue_started": "When did the customer's issue start? Say skip if unknown.",
        "ask_account_id": "Customer account, subscription, or order ID? Say skip if none.",
    },
    "ru": {
        "ask_company": (
            "Компания или организация клиента? Напишите «пропустить», если не актуально."
        ),
        "ask_city": (
            "Город или регион клиента? Напишите «пропустить», если неизвестно."
        ),
        "ask_contact_method": (
            "Как связаться с клиентом — телефон, email, мессенджер или любой способ? "
            "Напишите «пропустить», чтобы оставить текущий контакт."
        ),
        "ask_product": (
            "Какой продукт или услуга затронуты? Напишите «пропустить», если не уверены."
        ),
        "ask_urgency": (
            "Срочность для клиента — обычная или срочная? Напишите «пропустить», если не важно."
        ),
        "ask_issue_started": (
            "Когда у клиента началась проблема? Напишите «пропустить», если неизвестно."
        ),
        "ask_account_id": (
            "ID аккаунта, подписки или заказа клиента? Напишите «пропустить», если нет."
        ),
    },
}


def optional_offer_prompt(locale: DialogueLocale) -> str:
    return _OPTIONAL_OFFER[locale]


def get_optional_step_prompt(step: str, *, locale: DialogueLocale) -> str:
    prompts = _OPTIONAL_STEP_PROMPTS.get(locale) or _OPTIONAL_STEP_PROMPTS["en"]
    return prompts.get(step, prompts["ask_company"])
