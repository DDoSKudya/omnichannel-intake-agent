from app.analysis.rule_based import analyze_rule_based
from app.analysis.schemas import AnalyzerFn
from app.core.config import Settings

_PROVIDERS: dict[str, AnalyzerFn] = {
    "rule_based": analyze_rule_based,
}


def get_analyzer(settings: Settings) -> AnalyzerFn:
    return _PROVIDERS.get(settings.ai_provider, analyze_rule_based)
