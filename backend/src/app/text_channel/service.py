from app.intake.pipeline import run_intake_pipeline
from app.intake.repository import to_intake_request_detail
from app.intake.schemas import IntakeInput, IntakeRequestDetail


def create_text_intake(text: str) -> IntakeRequestDetail:
    return to_intake_request_detail(run_intake_pipeline(IntakeInput(channel="text", raw_text=text)))
