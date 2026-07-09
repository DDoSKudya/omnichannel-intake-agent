import base64

import httpx

from app.settings.runtime import RuntimeSettings


def synthesize_kokoro(text: str, runtime: RuntimeSettings) -> bytes:
    payload = {
        "model": "kokoro",
        "input": text,
        "voice": "af_bella",
        "response_format": "wav",
    }
    url = f"{runtime.kokoro_base_url.rstrip('/')}/v1/audio/speech"
    with httpx.Client(timeout=30.0) as client:
        response = client.post(url, json=payload)
        response.raise_for_status()
        return response.content


def to_audio_data_url(audio_bytes: bytes, mime_type: str = "audio/wav") -> str:
    encoded = base64.b64encode(audio_bytes).decode("ascii")
    return f"data:{mime_type};base64,{encoded}"
