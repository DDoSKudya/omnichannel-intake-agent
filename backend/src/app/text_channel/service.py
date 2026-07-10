from fastapi import UploadFile

from app.intake.attachments import persist_intake_attachments
from app.intake.pipeline import preview_intake_pipeline, run_intake_pipeline
from app.intake.repository import get_intake_request_detail, to_intake_request_detail
from app.intake.schemas import IntakeInput, IntakePreview, IntakeRequestDetail
from app.intake.types import CollectedSlots


async def preview_text_intake(
    raw_text: str,
    *,
    collected: CollectedSlots | None = None,
) -> IntakePreview:
    slots = collected if collected is not None else {}
    return preview_intake_pipeline(IntakeInput(channel="text", raw_text=raw_text, collected=slots))


async def create_text_intake(
    raw_text: str,
    files: list[UploadFile],
    *,
    collected: CollectedSlots | None = None,
) -> IntakeRequestDetail:
    slots = collected if collected is not None else {}
    row = run_intake_pipeline(IntakeInput(channel="text", raw_text=raw_text, collected=slots))
    await persist_intake_attachments(row, files)
    detail = get_intake_request_detail(row.id)
    if detail is None:
        return to_intake_request_detail(row)
    return detail
