from fastapi import APIRouter, status

from app.intake.schemas import IntakeRequestDetail, TextIntakeCreate
from app.text_channel.service import create_text_intake

router = APIRouter(tags=["text"])


@router.post(
    "/intake/text",
    status_code=status.HTTP_201_CREATED,
    response_model=IntakeRequestDetail,
)
def post_text_intake(body: TextIntakeCreate) -> IntakeRequestDetail:
    return create_text_intake(body.text)
