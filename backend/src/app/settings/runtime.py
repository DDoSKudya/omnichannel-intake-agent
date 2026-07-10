from dataclasses import dataclass

from app.core.config import settings as env_settings
from app.settings.repository import get_setting
from app.settings.schemas import AiProvider, coerce_ai_provider

AI_PROVIDER_KEY = "ai.provider"
AI_FALLBACK_KEY = "ai.fallback_to_rule_based"
OPENAI_API_KEY_SETTING = "ai.openai_api_key"
OPENAI_BASE_URL_SETTING = "ai.openai_base_url"
OPENAI_MODEL_KEY = "ai.openai_model"

DEFAULT_OPENAI_BASE_URL = "https://api.openai.com"


@dataclass(frozen=True, slots=True)
class RuntimeSettings:
    ai_provider: AiProvider
    ai_fallback_to_rule_based: bool
    ollama_base_url: str
    ollama_model: str
    openai_api_key: str
    openai_base_url: str
    openai_model: str


def get_runtime_settings() -> RuntimeSettings:
    provider = get_setting(AI_PROVIDER_KEY)
    fallback = get_setting(AI_FALLBACK_KEY)
    openai_key = get_setting(OPENAI_API_KEY_SETTING)
    openai_base_url = get_setting(OPENAI_BASE_URL_SETTING)
    openai_model = get_setting(OPENAI_MODEL_KEY)

    resolved_openai_key = env_settings.openai_api_key
    if openai_key is not None:
        resolved_openai_key = str(openai_key)

    resolved_openai_base_url = env_settings.openai_base_url
    if openai_base_url is not None:
        resolved_openai_base_url = str(openai_base_url)

    resolved_openai_model = env_settings.openai_model
    if openai_model is not None:
        resolved_openai_model = str(openai_model)

    return RuntimeSettings(
        ai_provider=coerce_ai_provider(
            env_settings.ai_provider if provider is None else str(provider)
        ),
        ai_fallback_to_rule_based=(
            env_settings.ai_fallback_to_rule_based if fallback is None else bool(fallback)
        ),
        ollama_base_url=env_settings.ollama_base_url,
        ollama_model=env_settings.ollama_model,
        openai_api_key=resolved_openai_key,
        openai_base_url=resolved_openai_base_url.rstrip("/"),
        openai_model=resolved_openai_model,
    )
