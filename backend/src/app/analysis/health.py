import httpx

_HEALTH_TIMEOUT = 2.0


def _http_ok(url: str) -> bool:
    try:
        return httpx.get(url, timeout=_HEALTH_TIMEOUT).status_code == 200
    except httpx.HTTPError:
        return False


def check_ollama_available(base_url: str) -> bool:
    return _http_ok(f"{base_url.rstrip('/')}/api/tags")


def check_kokoro_available(base_url: str) -> bool:
    return _http_ok(f"{base_url.rstrip('/')}/health")
