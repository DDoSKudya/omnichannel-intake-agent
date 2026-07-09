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
    openai_configured: bool


class TtsSettingsView(BaseModel):
    enabled: bool
    kokoro_available: bool


class SettingsView(BaseModel):
    ai: AiSettingsView
    tts: TtsSettingsView


class AiSettingsPatch(BaseModel):
    provider: AiProvider | None = None
    fallback_to_rule_based: bool | None = None


class TtsSettingsPatch(BaseModel):
    enabled: bool | None = None


class SettingsPatch(BaseModel):
    ai: AiSettingsPatch | None = None
    tts: TtsSettingsPatch | None = None


class TestAiResponse(BaseModel):
    provider: AiProvider
    request_type: str
    summary: str
    needs_human: bool


class TestTtsResponse(BaseModel):
    audio_url: str | None = None
    error: str | None = None


class TestAiRequest(BaseModel):
    text: str = Field(
        default="I was charged twice for my subscription.",
        min_length=1,
        max_length=1000,
    )
