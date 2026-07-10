from typing import Literal

DialogueStep = Literal[
    "llm",
    "ask_name",
    "ask_contact",
    "ask_issue",
    "ask_callback",
    "ask_optional_offer",
    "ask_company",
    "ask_city",
    "ask_contact_method",
    "ask_product",
    "ask_urgency",
    "ask_issue_started",
    "ask_account_id",
    "collecting_optional",
    "done",
]
