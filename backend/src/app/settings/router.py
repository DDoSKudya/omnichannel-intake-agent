from typing import NoReturn

from fastapi import APIRouter, HTTPException, status

from app.settings.schemas import (
    SettingsPatch,
    SettingsView,
    TestAiRequest,
    TestAiResponse,
    TestTtsResponse,
)
from app.settings.service import (
    AiProviderError,
    SettingsValidationError,
    get_settings_view,
    test_ai_analysis,
    test_tts_synthesis,
    update_settings,
)

router = APIRouter(tags=["settings"])


def _raise_settings_http_error(
    exc: SettingsValidationError | AiProviderError,
) -> NoReturn:
    match exc:
        case SettingsValidationError():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=str(exc),
            ) from None
        case AiProviderError():
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=str(exc),
            ) from None


@router.get("/settings", response_model=SettingsView)
def get_settings() -> SettingsView:
    return get_settings_view()


@router.patch("/settings", response_model=SettingsView)
def patch_settings(body: SettingsPatch) -> SettingsView:
    try:
        return update_settings(body)
    except SettingsValidationError as exc:
        _raise_settings_http_error(exc)


@router.post("/settings/test-ai", response_model=TestAiResponse)
def post_test_ai(body: TestAiRequest) -> TestAiResponse:
    try:
        return test_ai_analysis(body)
    except AiProviderError as exc:
        _raise_settings_http_error(exc)


@router.post("/settings/test-tts", response_model=TestTtsResponse)
def post_test_tts() -> TestTtsResponse:
    return test_tts_synthesis()
