from app.analysis.llm import request_chat_analysis
from app.analysis.ollama_runtime import ensure_ollama_model_loaded
from app.analysis.schemas import AnalysisResult, AnalyzerFn
from app.intake.types import CollectedSlots
from app.settings.runtime import RuntimeSettings


def build_ollama_analyzer(runtime: RuntimeSettings) -> AnalyzerFn:
    def analyze(text: str, collected: CollectedSlots) -> AnalysisResult:
        ensure_ollama_model_loaded(runtime.ollama_base_url, runtime.ollama_model)
        return request_chat_analysis(
            base_url=runtime.ollama_base_url,
            model=runtime.ollama_model,
            provider="ollama",
            text=text,
            collected=collected,
        )

    return analyze
