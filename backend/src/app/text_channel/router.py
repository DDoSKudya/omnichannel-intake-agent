from dataclasses import dataclass
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from app.intake.schemas import IntakePreview, IntakeRequestDetail
from app.intake.types import CollectedSlots
from app.text_channel.payload import TextIntakeFields
from app.text_channel.service import create_text_intake, preview_text_intake
from app.text_channel.validation import parse_text_intake_form

router = APIRouter(tags=["text"])


@dataclass(frozen=True, slots=True)
class ParsedTextIntake:
    payload: str
    collected: CollectedSlots
    uploads: list[UploadFile]


async def _parse_text_intake_form(
    customer_name: Annotated[str, Form(max_length=200)] = "",
    company_name: Annotated[str, Form(max_length=200)] = "",
    city_or_region: Annotated[str, Form(max_length=200)] = "",
    contact: Annotated[str, Form(max_length=200)] = "",
    preferred_contact_method: Annotated[str, Form(max_length=32)] = "",
    callback_time: Annotated[str, Form(max_length=200)] = "",
    account_or_order_id: Annotated[str, Form(max_length=120)] = "",
    product_or_service: Annotated[str, Form(max_length=200)] = "",
    urgency: Annotated[str, Form(max_length=32)] = "",
    issue_started_when: Annotated[str, Form(max_length=200)] = "",
    issue_description: Annotated[str, Form(max_length=5000)] = "",
    notes: Annotated[str, Form(max_length=5000)] = "",
    text: Annotated[str, Form(max_length=10_000)] = "",
    locale: Annotated[str, Form(max_length=8)] = "",
    files: Annotated[list[UploadFile] | None, File()] = None,
) -> ParsedTextIntake:
    uploads = files or []
    fields = TextIntakeFields(
        customer_name=customer_name,
        company_name=company_name,
        city_or_region=city_or_region,
        contact=contact,
        preferred_contact_method=preferred_contact_method,
        callback_time=callback_time,
        account_or_order_id=account_or_order_id,
        product_or_service=product_or_service,
        urgency=urgency,
        issue_started_when=issue_started_when,
        issue_description=issue_description,
        notes=notes,
        text=text,
    )
    payload, collected = parse_text_intake_form(fields, uploads, locale)
    return ParsedTextIntake(payload=payload, collected=collected, uploads=uploads)


TextIntakeForm = Annotated[ParsedTextIntake, Depends(_parse_text_intake_form)]


@router.post("/intake/text/preview", response_model=IntakePreview)
async def post_text_intake_preview(form: TextIntakeForm) -> IntakePreview:
    return await preview_text_intake(form.payload, collected=form.collected)


@router.post(
    "/intake/text",
    status_code=status.HTTP_201_CREATED,
    response_model=IntakeRequestDetail,
)
async def post_text_intake(form: TextIntakeForm) -> IntakeRequestDetail:
    try:
        return await create_text_intake(
            form.payload,
            form.uploads,
            collected=form.collected,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=str(exc),
        ) from None
