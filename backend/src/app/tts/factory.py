import httpx

from app.settings.runtime import RuntimeSettings, get_runtime_settings
from app.tts.kokoro import synthesize_kokoro, to_audio_data_url


def synthesize_speech(text: str, runtime: RuntimeSettings | None = None) -> str | None:
    runtime_settings = runtime or get_runtime_settings()
    if not runtime_settings.tts_enabled:
        return None
    try:
        audio_bytes = synthesize_kokoro(text, runtime_settings)
    except httpx.HTTPError:
        return None
    return to_audio_data_url(audio_bytes)
