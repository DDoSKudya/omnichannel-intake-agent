from typing import Literal

from pydantic import BaseModel, Field

AiProvider = Literal["rule_based", "ollama", "openai"]


def coerce_ai_provider(value: str) -> AiProvider:
    match value:
        case "ollama" | "openai":
            return value
        case _:
            return "rule_based"


class AiSettingsView(BaseModel):
    provider: AiProvider
    fallback_to_rule_based: bool
    ollama_available: bool
    ollama_model_loaded: bool
    ollama_error: str | None = None
    openai_configured: bool
    openai_available: bool
    openai_error: str | None = None
    openai_base_url: str
    openai_model: str


class SettingsView(BaseModel):
    ai: AiSettingsView


class AiSettingsPatch(BaseModel):
    provider: AiProvider | None = None
    fallback_to_rule_based: bool | None = None
    openai_api_key: str | None = None
    openai_base_url: str | None = None
    openai_model: str | None = None


class SettingsPatch(BaseModel):
    ai: AiSettingsPatch | None = None


class TestAiResponse(BaseModel):
    provider: AiProvider
    request_type: str
    summary: str
    needs_human: bool


class TestAiRequest(BaseModel):
    text: str = Field(
        default="I was charged twice for my subscription.",
        min_length=1,
        max_length=1000,
    )
