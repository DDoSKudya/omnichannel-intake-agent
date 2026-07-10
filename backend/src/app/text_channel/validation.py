from fastapi import HTTPException, UploadFile, status

from app.intake.locale import with_locale
from app.intake.types import CollectedSlots
from app.text_channel.payload import TextIntakeFields


def parse_text_intake_form(
    fields: TextIntakeFields,
    uploads: list[UploadFile],
    locale: str = "",
) -> tuple[str, CollectedSlots]:
    collected = fields.to_collected()
    if locale.strip():
        collected = with_locale(collected, locale)

    payload = fields.to_raw_payload()

    if fields.has_structured_input() and not uploads and not fields.has_required_structured():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="customer_name, contact and issue_description are required",
        )

    if not payload and not uploads:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="issue_description must not be empty",
        )

    if not payload and uploads:
        names = ", ".join(upload.filename for upload in uploads if upload.filename)
        payload = f"[Attachments: {names}]"

    return payload, collected
