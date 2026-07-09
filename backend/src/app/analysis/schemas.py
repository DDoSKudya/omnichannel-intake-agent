from collections.abc import Callable
from dataclasses import dataclass

from app.intake.types import CollectedSlots, IntakeDetails


@dataclass(frozen=True)
class AnalysisResult:
    request_type: str
    summary: str
    details: IntakeDetails
    needs_human: bool
    provider: str = "rule_based"


AnalyzerFn = Callable[[str, CollectedSlots], AnalysisResult]
