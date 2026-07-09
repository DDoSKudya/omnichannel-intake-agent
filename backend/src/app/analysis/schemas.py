from collections.abc import Callable
from dataclasses import dataclass

from app.intake.types import CollectedSlots, IntakeDetails
from app.settings.schemas import AiProvider


@dataclass(frozen=True)
class AnalysisResult:
    request_type: str
    summary: str
    details: IntakeDetails
    needs_human: bool
    provider: AiProvider = "rule_based"


AnalyzerFn = Callable[[str, CollectedSlots], AnalysisResult]
