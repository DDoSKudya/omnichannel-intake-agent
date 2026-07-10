from typing import Literal

DialogueLocale = Literal["en", "ru"]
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
                "Hello. Our office is closed right now. May I have your name, please?",
                "Good evening. You have reached our after-hours line. Who am I speaking with?",
                "Hi there. I am the virtual intake agent. Could you tell me your name?",
                "Thank you for calling outside business hours. May I start with your name?",
            ),
            "billing": (
                "Hello. I can help with billing questions after hours. May I have your name?",
                "Good evening. For payment-related matters, I will need your name first.",
            ),
            "support": (
                "Hello. I will help capture your technical issue for the team. What is your name?",
                "Hi. Our support line is closed, but I can take details. Who am I speaking with?",
            ),
            "sales": (
                "Hello. I can pass sales inquiries to the team. May I have your name, please?",
                "Good evening. For product or pricing questions, let us start with your name.",
            ),
            "unknown": ("Hello. Our office is closed. May I have your name?",),
        },
        "ask_contact": {
            "general": (
                "Thank you, {name}. How can we reach you — phone or email?",
                "Got it, {name}. What is the best contact number or email for you?",
                "Thanks, {name}. Please share a phone number or email where we can call back.",
                "Appreciate that, {name}. How should our team contact you?",
            ),
            "billing": (
                "Thank you, {name}. For billing follow-up, what phone or email should we use?",
                "Thanks, {name}. Please share the contact tied to your account.",
            ),
            "support": (
                "Thank you, {name}. What number or email should support use for updates?",
                "Got it, {name}. Share the best contact in case we need to troubleshoot.",
            ),
            "sales": (
                "Thank you, {name}. Where can our sales team reach you?",
                "Thanks, {name}. Please leave a phone or email for a sales callback.",
            ),
            "unknown": ("How can we contact you, {name}?",),
        },
        "ask_issue": {
            "general": (
                "Please describe your request in a few words.",
                "What can we help you with today?",
                "Briefly tell me what happened or what you need.",
            ),
            "billing": (
                "Please describe the billing issue — charges, invoices, or refunds.",
                "What payment or subscription problem are you experiencing?",
                "Tell me briefly about the charge or invoice concern.",
                "Which billing detail should our team review first?",
            ),
            "support": (
                "What seems to be wrong with the device or service?",
                "Please describe the error or connection problem.",
                "What happened before the issue started?",
                "Tell me the symptoms — what is not working as expected?",
            ),
            "sales": (
                "What product or plan are you interested in?",
                "Tell me what you would like to buy or learn about.",
                "Which offer or subscription are you considering?",
            ),
            "unknown": ("Please describe your issue briefly.",),
        },
        "ask_callback": {
            "general": (
                "When is a convenient time for us to call you back?",
                "What time window works best for a callback?",
                "When should our team follow up with you?",
            ),
            "billing": (
                "When can our billing team call you about this charge?",
                "What time suits you for a payment follow-up call?",
                "When should finance reach you to resolve the billing issue?",
            ),
            "support": (
                "When can support call you to troubleshoot this issue?",
                "What time works for a technical follow-up?",
                "When should an engineer call back about the device problem?",
            ),
            "sales": (
                "When would you like a sales specialist to call about pricing?",
                "What time is best for a product consultation?",
                "When can sales reach you to discuss the offer?",
            ),
            "unknown": ("When is a good time to call you back?",),
        },
    },
    "ru": {
        "ask_name": {
            "general": (
                "Здравствуйте. Сейчас офис закрыт. Подскажите, пожалуйста, как вас зовут?",
                "Добрый вечер. Вы попали на линию вне рабочего времени. Как к вам обращаться?",
                (
                    "Здравствуйте. Я виртуальный агент приёма обращений. "
                    "Назовите, пожалуйста, ваше имя."
                ),
                "Спасибо за звонок вне часов работы. Начнём с вашего имени.",
            ),
            "billing": (
                "Здравствуйте. Помогу зафиксировать вопрос по оплате. Как вас зовут?",
                "Добрый вечер. По вопросам платежей сначала уточню ваше имя.",
            ),
            "support": (
                "Здравствуйте. Запишу техническую проблему для команды поддержки. Как вас зовут?",
                "Здравствуйте. Линия поддержки закрыта, но я приму детали. Ваше имя?",
            ),
            "sales": (
                "Здравствуйте. Передам запрос в отдел продаж. Как вас зовут?",
                "Добрый вечер. По продуктам и ценам начнём с вашего имени.",
            ),
            "unknown": ("Здравствуйте. Офис закрыт. Как вас зовут?",),
        },
        "ask_contact": {
            "general": (
                "Спасибо, {name}. Как с вами связаться — телефон или email?",
                "Понял(а), {name}. Оставьте номер телефона или email для связи.",
                "Спасибо, {name}. Укажите контакт, по которому мы сможем перезвонить.",
                "Хорошо, {name}. Куда лучше написать или позвонить?",
            ),
            "billing": (
                "Спасибо, {name}. Для вопроса по оплате укажите контакт, привязанный к аккаунту.",
                "Спасибо, {name}. Оставьте телефон или email для отдела биллинга.",
            ),
            "support": (
                "Спасибо, {name}. Какой номер или email использовать для связи по проблеме?",
                "Понял(а), {name}. Оставьте контакт на случай уточнений от поддержки.",
            ),
            "sales": (
                "Спасибо, {name}. Куда может позвонить менеджер по продажам?",
                "Спасибо, {name}. Укажите телефон или email для консультации.",
            ),
            "unknown": ("Как с вами связаться, {name}?",),
        },
        "ask_issue": {
            "general": (
                "Кратко опишите, пожалуйста, суть обращения.",
                "Чем мы можем помочь?",
                "Расскажите в нескольких словах, что произошло или что вам нужно.",
            ),
            "billing": (
                "Опишите вопрос по оплате — списание, счёт или возврат.",
                "Какая именно проблема с платежом или подпиской?",
                "Расскажите кратко о спорном списании или счёте.",
                "Что в биллинге нужно проверить в первую очередь?",
            ),
            "support": (
                "Что именно не работает в устройстве или сервисе?",
                "Опишите ошибку или проблему с подключением.",
                "Что происходило перед появлением сбоя?",
                "Какие симптомы вы наблюдаете?",
            ),
            "sales": (
                "Какой продукт или тариф вас интересует?",
                "Расскажите, что хотите купить или узнать.",
                "Какое предложение или подписку вы рассматриваете?",
            ),
            "unknown": ("Кратко опишите проблему.",),
        },
        "ask_callback": {
            "general": (
                "Когда вам удобно, чтобы мы перезвонили?",
                "В какое время лучше связаться с вами?",
                "Когда команде удобно сделать обратный звонок?",
            ),
            "billing": (
                "Когда биллинг может перезвонить по этому списанию?",
                "В какое время удобен звонок по вопросу оплаты?",
                "Когда связаться с вами по финансовому вопросу?",
            ),
            "support": (
                "Когда поддержка может перезвонить по этой проблеме?",
                "В какое время удобен технический звонок?",
                "Когда инженеру связаться с вами по сбою?",
            ),
            "sales": (
                "Когда менеджер по продажам может позвонить по ценам?",
                "В какое время удобна консультация по продукту?",
                "Когда отдел продаж может с вами связаться?",
            ),
            "unknown": ("Когда вам перезвонить?",),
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
        "I have the essentials. Would you like to add optional details "
        "(company, product, urgency, account ID)? Say yes to continue or no to finish."
    ),
    "ru": (
        "Основные данные записаны. Хотите добавить необязательные детали "
        "(компания, продукт, срочность, ID аккаунта)? "
        "Ответьте «да», чтобы продолжить, или «нет», чтобы завершить."
    ),
}

_OPTIONAL_STEP_PROMPTS: dict[DialogueLocale, dict[str, str]] = {
    "en": {
        "ask_company": "What company or organization is this for? Say skip if not applicable.",
        "ask_city": "Which city or region are you in? Say skip if you prefer not to share.",
        "ask_contact_method": (
            "How should we contact you — phone, email, messenger, or any? "
            "Say skip to keep the current contact."
        ),
        "ask_product": "Which product or service is affected? Say skip if unsure.",
        "ask_urgency": "Is this normal or urgent? Say skip if it does not matter.",
        "ask_issue_started": "When did the issue start? Say skip if you do not know.",
        "ask_account_id": "Do you have an account, subscription, or order ID? Say skip if none.",
    },
    "ru": {
        "ask_company": (
            "Укажите компанию или организацию. Напишите «пропустить», если не актуально."
        ),
        "ask_city": (
            "Из какого вы города или региона? Напишите «пропустить», если не хотите указывать."
        ),
        "ask_contact_method": (
            "Как удобнее связаться — телефон, email, мессенджер или любой способ? "
            "Напишите «пропустить», чтобы оставить текущий контакт."
        ),
        "ask_product": (
            "Какой продукт или услуга затронуты? Напишите «пропустить», если не уверены."
        ),
        "ask_urgency": (
            "Насколько срочно — обычная или срочная? Напишите «пропустить», если не важно."
        ),
        "ask_issue_started": "Когда началась проблема? Напишите «пропустить», если не помните.",
        "ask_account_id": (
            "Есть ID аккаунта, подписки или заказа? Напишите «пропустить», если нет."
        ),
    },
}


def optional_offer_prompt(locale: DialogueLocale) -> str:
    return _OPTIONAL_OFFER[locale]


def get_optional_step_prompt(step: str, *, locale: DialogueLocale) -> str:
    prompts = _OPTIONAL_STEP_PROMPTS.get(locale) or _OPTIONAL_STEP_PROMPTS["en"]
    return prompts.get(step, prompts["ask_company"])
