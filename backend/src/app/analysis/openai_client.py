from app.analysis.llm import request_chat_analysis
from app.analysis.schemas import AnalysisResult, AnalyzerFn
from app.intake.types import CollectedSlots
from app.settings.runtime import RuntimeSettings

OPENAI_BASE_URL = "https://api.openai.com"


def build_openai_analyzer(runtime: RuntimeSettings) -> AnalyzerFn:
    def analyze(text: str, collected: CollectedSlots) -> AnalysisResult:
        if not runtime.openai_api_key:
            msg = "openai api key is not configured"
            raise ValueError(msg)
        return request_chat_analysis(
            base_url=OPENAI_BASE_URL,
            model=runtime.openai_model,
            provider="openai",
            text=text,
            collected=collected,
            api_key=runtime.openai_api_key,
        )

    return analyze
