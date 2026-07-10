"""Load and unload Ollama models in RAM based on active AI provider."""

from __future__ import annotations

import json
import logging
import threading

import httpx

from app.analysis.health import check_ollama_available

logger = logging.getLogger(__name__)

_PULL_TIMEOUT = 600.0
_REQUEST_TIMEOUT = 120.0
_UNLOAD_TIMEOUT = 30.0
_TAGS_TIMEOUT = 5.0

_load_lock = threading.Lock()


class OllamaRuntimeError(RuntimeError): ...


def is_model_loaded_in_memory(base_url: str, model: str) -> bool:
    if not check_ollama_available(base_url):
        return False
    try:
        loaded = _list_loaded_models(base_url)
    except httpx.HTTPError:
        return False
    return _matches_model(model, loaded)


def ensure_ollama_model_loaded(base_url: str, model: str) -> None:
    if not check_ollama_available(base_url):
        msg = "ollama is not available"
        raise OllamaRuntimeError(msg)

    if not _model_on_disk(base_url, model):
        logger.info("Pulling Ollama model %s", model)
        _pull_model(base_url, model)

    if is_model_loaded_in_memory(base_url, model):
        return

    logger.info("Loading Ollama model %s into memory", model)
    _warm_model(base_url, model)


def unload_ollama_model(base_url: str, model: str) -> None:
    if not check_ollama_available(base_url):
        return
    if not is_model_loaded_in_memory(base_url, model):
        return

    logger.info("Unloading Ollama model %s from memory", model)
    url = f"{base_url.rstrip('/')}/api/chat"
    try:
        httpx.post(
            url,
            json={
                "model": model,
                "messages": [{"role": "user", "content": " "}],
                "stream": False,
                "keep_alive": 0,
                "options": {"num_predict": 1},
            },
            timeout=_UNLOAD_TIMEOUT,
        )
    except httpx.HTTPError as exc:
        logger.warning("Failed to unload Ollama model %s: %s", model, exc)


def sync_ollama_for_provider(
    *,
    previous_provider: str,
    current_provider: str,
    base_url: str,
    model: str,
) -> None:
    if not check_ollama_available(base_url):
        return
    if current_provider == "ollama" and previous_provider != "ollama":
        schedule_ollama_model_load(base_url, model)
    elif previous_provider == "ollama" and current_provider != "ollama":
        unload_ollama_model(base_url, model)


def schedule_ollama_model_load(base_url: str, model: str) -> None:
    if not check_ollama_available(base_url):
        return

    def _run() -> None:
        with _load_lock:
            try:
                ensure_ollama_model_loaded(base_url, model)
            except OllamaRuntimeError:
                logger.exception("Background Ollama model load failed for %s", model)

    threading.Thread(target=_run, daemon=True, name="ollama-model-load").start()


def sync_ollama_on_startup(*, provider: str, base_url: str, model: str) -> None:
    if not check_ollama_available(base_url):
        return
    if provider == "ollama":
        schedule_ollama_model_load(base_url, model)
    else:
        unload_ollama_model(base_url, model)


def _matches_model(model: str, names: list[str]) -> bool:
    return any(name == model or name.startswith(f"{model}:") for name in names)


def _list_loaded_models(base_url: str) -> list[str]:
    url = f"{base_url.rstrip('/')}/api/ps"
    response = httpx.get(url, timeout=_TAGS_TIMEOUT)
    response.raise_for_status()
    payload = response.json()
    models = payload.get("models", [])
    return [str(item["name"]) for item in models if "name" in item]


def _model_on_disk(base_url: str, model: str) -> bool:
    url = f"{base_url.rstrip('/')}/api/tags"
    response = httpx.get(url, timeout=_TAGS_TIMEOUT)
    response.raise_for_status()
    models = response.json().get("models", [])
    names = [str(item.get("name", "")) for item in models]
    return _matches_model(model, names)


def _pull_model(base_url: str, model: str) -> None:
    url = f"{base_url.rstrip('/')}/api/pull"
    try:
        with httpx.stream(
            "POST",
            url,
            json={"name": model, "stream": True},
            timeout=_PULL_TIMEOUT,
        ) as response:
            response.raise_for_status()
            for line in response.iter_lines():
                if not line:
                    continue
                status = json.loads(line).get("status")
                if status == "success":
                    return
    except httpx.HTTPError as exc:
        msg = f"failed to pull ollama model {model}"
        raise OllamaRuntimeError(msg) from exc

    if not _model_on_disk(base_url, model):
        msg = f"ollama model {model} is not available after pull"
        raise OllamaRuntimeError(msg)


def _warm_model(base_url: str, model: str) -> None:
    url = f"{base_url.rstrip('/')}/api/chat"
    try:
        httpx.post(
            url,
            json={
                "model": model,
                "messages": [{"role": "user", "content": "ok"}],
                "stream": False,
                "options": {"num_predict": 1},
            },
            timeout=_REQUEST_TIMEOUT,
        ).raise_for_status()
    except httpx.HTTPError as exc:
        msg = f"failed to load ollama model {model} into memory"
        raise OllamaRuntimeError(msg) from exc
