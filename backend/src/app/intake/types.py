from typing import TypedDict, cast

CollectedSlots = dict[str, str]


class IntakeMetadata(TypedDict, total=False):
    voice_session_id: str


class IntakeDetails(TypedDict, total=False):
    customer_name: str
    contact: str
    issue_description: str
    callback_time: str
    missing_fields: list[str]


class SourcePayload(TypedDict, total=False):
    raw_text: str
    collected: CollectedSlots
    metadata: IntakeMetadata


def _as_mapping(value: object) -> dict[str, object]:
    if not isinstance(value, dict):
        msg = "must be a JSON object"
        raise ValueError(msg)
    return value


def require_intake_details(value: object) -> IntakeDetails:
    return cast(IntakeDetails, _as_mapping(value))


def require_source_payload(value: object) -> SourcePayload:
    return cast(SourcePayload, _as_mapping(value))


def empty_collected_slots() -> CollectedSlots:
    return {}


def empty_intake_metadata() -> IntakeMetadata:
    return {}


def empty_intake_details() -> IntakeDetails:
    return {}


def empty_source_payload() -> SourcePayload:
    return {}
