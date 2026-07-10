import time

import httpx

_HEALTH_TIMEOUT = 2.0
_HTTP_OK_STATUS = 200
_OPENAI_PROBE_TIMEOUT = 8.0
_OPENAI_PROBE_TTL_SECONDS = 60.0

_openai_probe_cache: dict[str, tuple[float, bool, str | None]] = {}


def _http_ok(url: str) -> bool:
    try:
        return httpx.get(url, timeout=_HEALTH_TIMEOUT).status_code == _HTTP_OK_STATUS
    except httpx.HTTPError:
        return False


def check_ollama_available(base_url: str) -> bool:
    return _http_ok(f"{base_url.rstrip('/')}/api/tags")


def clear_openai_probe_cache() -> None:
    _openai_probe_cache.clear()


def probe_openai(base_url: str, api_key: str) -> tuple[bool, str | None]:
    key = api_key.strip()
    if not key:
        return False, None

    normalized_base = base_url.strip().rstrip("/")
    cache_key = f"{normalized_base}\0{key}"

    now = time.monotonic()
    cached = _openai_probe_cache.get(cache_key)
    if cached is not None and now - cached[0] < _OPENAI_PROBE_TTL_SECONDS:
        return cached[1], cached[2]

    try:
        response = httpx.get(
            f"{normalized_base}/v1/models",
            headers={"Authorization": f"Bearer {key}"},
            timeout=_OPENAI_PROBE_TIMEOUT,
        )
    except httpx.HTTPError:
        result: tuple[bool, str | None] = (False, "api is unreachable")
        _openai_probe_cache[cache_key] = (now, result[0], result[1])
        return result

    if response.status_code == _HTTP_OK_STATUS:
        result = (True, None)
    elif response.status_code == 401:
        result = (False, "api key is invalid or expired")
    elif response.status_code == 429:
        result = (False, "api quota exceeded or rate limited")
    else:
        result = (False, f"api returned status {response.status_code}")

    _openai_probe_cache[cache_key] = (now, result[0], result[1])
    return result
