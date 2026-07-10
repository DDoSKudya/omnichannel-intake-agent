from app.analysis.llm import request_chat_analysis
from app.analysis.schemas import AnalysisResult, AnalyzerFn
from app.intake.types import CollectedSlots
from app.settings.runtime import RuntimeSettings


def build_openai_analyzer(runtime: RuntimeSettings) -> AnalyzerFn:
    def analyze(text: str, collected: CollectedSlots) -> AnalysisResult:
        if not runtime.openai_api_key:
            msg = "openai api key is not configured"
            raise ValueError(msg)
        return request_chat_analysis(
            base_url=runtime.openai_base_url,
            model=runtime.openai_model,
            provider="openai",
            text=text,
            collected=collected,
            api_key=runtime.openai_api_key,
        )

    return analyze
