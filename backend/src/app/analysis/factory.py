from app.analysis.errors import ANALYZER_ERRORS
from app.analysis.ollama import build_ollama_analyzer
from app.analysis.openai_client import build_openai_analyzer
from app.analysis.rule_based import analyze_rule_based
from app.analysis.schemas import AnalysisResult, AnalyzerFn
from app.intake.types import CollectedSlots
from app.settings.runtime import RuntimeSettings


def get_analyzer(runtime: RuntimeSettings) -> AnalyzerFn:
    primary = _build_primary_analyzer(runtime)
    if runtime.ai_provider == "rule_based" or not runtime.ai_fallback_to_rule_based:
        return primary
    return _with_fallback(primary, analyze_rule_based)


def _build_primary_analyzer(runtime: RuntimeSettings) -> AnalyzerFn:
    if runtime.ai_provider == "ollama":
        return build_ollama_analyzer(runtime)
    if runtime.ai_provider == "openai":
        return build_openai_analyzer(runtime)
    return analyze_rule_based


def _with_fallback(primary: AnalyzerFn, fallback: AnalyzerFn) -> AnalyzerFn:
    def analyze(text: str, collected: CollectedSlots) -> AnalysisResult:
        try:
            return primary(text, collected)
        except ANALYZER_ERRORS:
            return fallback(text, collected)

    return analyze
