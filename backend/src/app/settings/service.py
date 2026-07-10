from app.analysis.errors import ANALYZER_ERRORS
from app.analysis.factory import get_analyzer
from app.analysis.health import check_ollama_available
from app.settings.repository import upsert_setting
from app.settings.runtime import (
    AI_FALLBACK_KEY,
    AI_PROVIDER_KEY,
    OPENAI_API_KEY_SETTING,
    OPENAI_MODEL_KEY,
    RuntimeSettings,
    get_runtime_settings,
)
from app.settings.schemas import (
    AiProvider,
    AiSettingsView,
    SettingsPatch,
    SettingsView,
    TestAiRequest,
    TestAiResponse,
)


class SettingsValidationError(ValueError): ...


class AiProviderError(RuntimeError): ...


def get_settings_view() -> SettingsView:
    return _build_settings_view(get_runtime_settings())


def update_settings(patch: SettingsPatch) -> SettingsView:
    if patch.ai is not None:
        if patch.ai.openai_api_key is not None:
            key = patch.ai.openai_api_key.strip()
            upsert_setting(OPENAI_API_KEY_SETTING, key)
        if patch.ai.openai_model is not None:
            model = patch.ai.openai_model.strip()
            if not model:
                msg = "openai model must not be empty"
                raise SettingsValidationError(msg)
            upsert_setting(OPENAI_MODEL_KEY, model)
        if patch.ai.provider is not None:
            _validate_ai_provider(patch.ai.provider, get_runtime_settings())
            upsert_setting(AI_PROVIDER_KEY, patch.ai.provider)
        if patch.ai.fallback_to_rule_based is not None:
            upsert_setting(AI_FALLBACK_KEY, patch.ai.fallback_to_rule_based)

    return get_settings_view()


def test_ai_analysis(body: TestAiRequest) -> TestAiResponse:
    runtime = get_runtime_settings()
    try:
        result = get_analyzer(runtime)(body.text, {})
    except ANALYZER_ERRORS as exc:
        raise AiProviderError(str(exc)) from exc

    return TestAiResponse(
        provider=result.provider,
        request_type=result.request_type,
        summary=result.summary,
        needs_human=result.needs_human,
    )


def _build_settings_view(runtime: RuntimeSettings) -> SettingsView:
    return SettingsView(
        ai=AiSettingsView(
            provider=runtime.ai_provider,
            fallback_to_rule_based=runtime.ai_fallback_to_rule_based,
            ollama_available=check_ollama_available(runtime.ollama_base_url),
            openai_configured=bool(runtime.openai_api_key),
            openai_model=runtime.openai_model,
        ),
    )


def _validate_ai_provider(provider: AiProvider, runtime: RuntimeSettings) -> None:
    if provider == "openai" and not runtime.openai_api_key:
        msg = "openai provider requires an API key"
        raise SettingsValidationError(msg)
    if provider == "ollama" and not check_ollama_available(runtime.ollama_base_url):
        msg = "ollama is not available"
        raise SettingsValidationError(msg)
