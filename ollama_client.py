"""HTTP client for local Ollama LLM inference."""

from __future__ import annotations

import logging
from typing import Iterator

import requests

logger = logging.getLogger(__name__)

OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_GENERATE_URL = f"{OLLAMA_BASE_URL}/api/generate"
DEFAULT_MODEL = "phi3:mini"
REQUEST_TIMEOUT = 120


def is_ollama_running() -> bool:
    """Return True if the Ollama server responds to a health check."""
    try:
        response = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=5)
        return response.status_code == 200
    except requests.RequestException:
        return False


def generate(prompt: str, model: str = DEFAULT_MODEL, stream: bool = False) -> str:
    """Send a prompt to Ollama and return the generated text."""
    logger.info("Sending prompt to Ollama model=%s (stream=%s)", model, stream)

    payload = {
        "model": model,
        "prompt": prompt,
        "stream": stream,
    }

    try:
        response = requests.post(
            OLLAMA_GENERATE_URL,
            json=payload,
            timeout=REQUEST_TIMEOUT,
            stream=stream,
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        logger.error("Ollama request failed: %s", exc)
        raise RuntimeError(
            "Cannot reach Ollama at http://localhost:11434. "
            "Start Ollama and run: ollama pull phi3:mini"
        ) from exc

    if stream:
        return _collect_stream(response)

    data = response.json()
    return data.get("response", "").strip()


def generate_stream(prompt: str, model: str = DEFAULT_MODEL) -> Iterator[str]:
    """Stream tokens from Ollama as they are generated."""
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": True,
    }

    try:
        response = requests.post(
            OLLAMA_GENERATE_URL,
            json=payload,
            timeout=REQUEST_TIMEOUT,
            stream=True,
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        logger.error("Ollama stream request failed: %s", exc)
        raise RuntimeError(
            "Cannot reach Ollama at http://localhost:11434. "
            "Start Ollama and run: ollama pull phi3:mini"
        ) from exc

    for line in response.iter_lines(decode_unicode=True):
        if not line:
            continue
        import json

        chunk = json.loads(line)
        token = chunk.get("response", "")
        if token:
            yield token
        if chunk.get("done"):
            break


def _collect_stream(response: requests.Response) -> str:
    import json

    parts: list[str] = []
    for line in response.iter_lines(decode_unicode=True):
        if not line:
            continue
        chunk = json.loads(line)
        parts.append(chunk.get("response", ""))
        if chunk.get("done"):
            break
    return "".join(parts).strip()
