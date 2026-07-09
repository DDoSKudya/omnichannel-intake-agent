from dataclasses import dataclass
from typing import Literal

from app.intake.types import CollectedSlots

DialogueStep = Literal["ask_name", "ask_contact", "ask_issue", "ask_callback", "done"]


@dataclass(frozen=True, slots=True)
class StepDefinition:
    key: DialogueStep
    slot: str
    prompt: str


STEP_DEFINITIONS: tuple[StepDefinition, ...] = (
    StepDefinition(
        "ask_name",
        "customer_name",
        "Hello. Our office is closed. May I have your name?",
    ),
    StepDefinition("ask_contact", "contact", "How can we contact you?"),
    StepDefinition("ask_issue", "issue_description", "Please describe your issue briefly."),
    StepDefinition("ask_callback", "callback_time", "When is a good time to call you back?"),
)

ACTIVE_STEPS: tuple[DialogueStep, ...] = tuple(step.key for step in STEP_DEFINITIONS)
_ACTIVE_STEP_SET: frozenset[DialogueStep] = frozenset(ACTIVE_STEPS)
_STEP_BY_KEY = {step.key: step for step in STEP_DEFINITIONS}
_STEP_ORDER = {step.key: index for index, step in enumerate(STEP_DEFINITIONS)}

INITIAL_STEP = ACTIVE_STEPS[0]


@dataclass(frozen=True, slots=True)
class DialogueTurnResult:
    collected: CollectedSlots
    next_step: DialogueStep
    done: bool


def parse_active_step(value: str) -> DialogueStep:
    if value not in _ACTIVE_STEP_SET:
        msg = f"unknown dialogue step: {value}"
        raise ValueError(msg)
    return value


def get_bot_message(step: DialogueStep) -> str:
    if step == "done":
        msg = "dialogue is finished"
        raise ValueError(msg)
    return _STEP_BY_KEY[step].prompt


def apply_user_reply(
    current_step: DialogueStep,
    collected: CollectedSlots,
    message: str,
) -> DialogueTurnResult:
    if current_step == "done":
        msg = "dialogue already finished"
        raise ValueError(msg)

    definition = _STEP_BY_KEY[current_step]
    updated = {**collected, definition.slot: message.strip()}

    next_index = _STEP_ORDER[current_step] + 1
    if next_index == len(STEP_DEFINITIONS):
        return DialogueTurnResult(collected=updated, next_step="done", done=True)

    return DialogueTurnResult(
        collected=updated,
        next_step=ACTIVE_STEPS[next_index],
        done=False,
    )
