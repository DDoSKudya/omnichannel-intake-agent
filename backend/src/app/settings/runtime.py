from dataclasses import dataclass

from app.core.config import settings as env_settings
from app.settings.repository import get_setting
from app.settings.schemas import AiProvider, coerce_ai_provider

AI_PROVIDER_KEY = "ai.provider"
AI_FALLBACK_KEY = "ai.fallback_to_rule_based"
TTS_ENABLED_KEY = "tts.enabled"


@dataclass(frozen=True, slots=True)
class RuntimeSettings:
    ai_provider: AiProvider
    ai_fallback_to_rule_based: bool
    tts_enabled: bool
    ollama_base_url: str
    ollama_model: str
    openai_api_key: str
    openai_model: str
    kokoro_base_url: str


def get_runtime_settings() -> RuntimeSettings:
    provider = get_setting(AI_PROVIDER_KEY)
    fallback = get_setting(AI_FALLBACK_KEY)
    tts_enabled = get_setting(TTS_ENABLED_KEY)

    return RuntimeSettings(
        ai_provider=coerce_ai_provider(
            env_settings.ai_provider if provider is None else str(provider)
        ),
        ai_fallback_to_rule_based=(
            env_settings.ai_fallback_to_rule_based if fallback is None else bool(fallback)
        ),
        tts_enabled=env_settings.tts_enabled if tts_enabled is None else bool(tts_enabled),
        ollama_base_url=env_settings.ollama_base_url,
        ollama_model=env_settings.ollama_model,
        openai_api_key=env_settings.openai_api_key,
        openai_model=env_settings.openai_model,
        kokoro_base_url=env_settings.kokoro_base_url,
    )
