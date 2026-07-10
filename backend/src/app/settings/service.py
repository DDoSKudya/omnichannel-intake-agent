from app.analysis.errors import ANALYZER_ERRORS
from app.analysis.factory import get_analyzer
from app.analysis.health import (
    check_ollama_available,
    clear_openai_probe_cache,
    probe_openai,
)
from app.analysis.ollama_runtime import (
    is_model_loaded_in_memory,
    sync_ollama_for_provider,
)
from app.settings.repository import upsert_setting
from app.settings.runtime import (
    AI_FALLBACK_KEY,
    AI_PROVIDER_KEY,
    OPENAI_API_KEY_SETTING,
    OPENAI_BASE_URL_SETTING,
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
    previous = get_runtime_settings()
    previous_provider = previous.ai_provider

    if patch.ai is not None:
        if patch.ai.openai_api_key is not None:
            key = patch.ai.openai_api_key.strip()
            upsert_setting(OPENAI_API_KEY_SETTING, key)
            clear_openai_probe_cache()
        if patch.ai.openai_base_url is not None:
            base_url = _normalize_openai_base_url(patch.ai.openai_base_url)
            upsert_setting(OPENAI_BASE_URL_SETTING, base_url)
            clear_openai_probe_cache()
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

    current = get_runtime_settings()
    if patch.ai is not None and patch.ai.provider is not None:
        sync_ollama_for_provider(
            previous_provider=previous_provider,
            current_provider=current.ai_provider,
            base_url=current.ollama_base_url,
            model=current.ollama_model,
        )

    return _build_settings_view(current)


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
    ollama_available = check_ollama_available(runtime.ollama_base_url)
    ollama_error = None if ollama_available else "ollama is not reachable"

    openai_configured = bool(runtime.openai_api_key)
    openai_available = False
    openai_error = None
    if openai_configured:
        openai_available, openai_error = probe_openai(
            runtime.openai_base_url,
            runtime.openai_api_key,
        )

    return SettingsView(
        ai=AiSettingsView(
            provider=runtime.ai_provider,
            fallback_to_rule_based=runtime.ai_fallback_to_rule_based,
            ollama_available=ollama_available,
            ollama_model_loaded=(
                is_model_loaded_in_memory(runtime.ollama_base_url, runtime.ollama_model)
                if ollama_available
                else False
            ),
            ollama_error=ollama_error,
            openai_configured=openai_configured,
            openai_available=openai_available,
            openai_error=openai_error,
            openai_base_url=runtime.openai_base_url,
            openai_model=runtime.openai_model,
        ),
    )


def _normalize_openai_base_url(value: str) -> str:
    base_url = value.strip().rstrip("/")
    if not base_url:
        msg = "api base url must not be empty"
        raise SettingsValidationError(msg)
    if not base_url.startswith(("http://", "https://")):
        msg = "api base url must start with http:// or https://"
        raise SettingsValidationError(msg)
    return base_url


def _validate_ai_provider(provider: AiProvider, runtime: RuntimeSettings) -> None:
    if provider == "openai" and not runtime.openai_api_key:
        msg = "openai provider requires an API key"
        raise SettingsValidationError(msg)
    if provider == "ollama" and not check_ollama_available(runtime.ollama_base_url):
        msg = "ollama is not available"
        raise SettingsValidationError(msg)
