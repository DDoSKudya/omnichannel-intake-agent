from app.analysis.llm import request_chat_analysis
from app.analysis.schemas import AnalysisResult, AnalyzerFn
from app.intake.types import CollectedSlots
from app.settings.runtime import RuntimeSettings


def build_ollama_analyzer(runtime: RuntimeSettings) -> AnalyzerFn:
    def analyze(text: str, collected: CollectedSlots) -> AnalysisResult:
        return request_chat_analysis(
            base_url=runtime.ollama_base_url,
            model=runtime.ollama_model,
            provider="ollama",
            text=text,
            collected=collected,
        )

    return analyze
