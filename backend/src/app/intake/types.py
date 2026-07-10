from typing import TypedDict, cast

CollectedSlots = dict[str, str]

_INTAKE_DETAIL_STRING_KEYS = (
    "customer_name",
    "company_name",
    "city_or_region",
    "contact",
    "preferred_contact_method",
    "callback_time",
    "account_or_order_id",
    "product_or_service",
    "urgency",
    "issue_started_when",
    "issue_description",
)


class IntakeMetadata(TypedDict, total=False):
    voice_session_id: str


class IntakeDetails(TypedDict, total=False):
    customer_name: str
    company_name: str
    city_or_region: str
    contact: str
    preferred_contact_method: str
    callback_time: str
    account_or_order_id: str
    product_or_service: str
    urgency: str
    issue_started_when: str
    issue_description: str
    missing_fields: list[str]


class SourcePayload(TypedDict, total=False):
    raw_text: str
    collected: CollectedSlots
    metadata: IntakeMetadata


def _as_mapping(value: object) -> dict[str, object]:
    if not isinstance(value, dict):
        raise ValueError("must be a JSON object")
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


def sanitize_intake_details(raw: object) -> IntakeDetails:
    if not isinstance(raw, dict):
        return {}
    slots: dict[str, str | list[str]] = {}
    for key in _INTAKE_DETAIL_STRING_KEYS:
        value = raw.get(key)
        if isinstance(value, str) and (stripped := value.strip()):
            slots[key] = stripped
    missing = raw.get("missing_fields")
    if isinstance(missing, list):
        fields = [item.strip() for item in missing if isinstance(item, str) and item.strip()]
        if fields:
            slots["missing_fields"] = fields
    return cast(IntakeDetails, slots)
