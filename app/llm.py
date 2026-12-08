from __future__ import annotations

import json
import time
from typing import Any

import httpx

from .config import Settings


class LLMError(RuntimeError):
    """A provider failed in a way the user needs to see."""


class LLMClient:
    def generate_json(self, system: str, user: str) -> dict[str, Any]:
        raise NotImplementedError


class GeminiLLM(LLMClient):
    def __init__(self, settings: Settings) -> None:
        if not settings.gemini_api_key:
            raise LLMError("GEMINI_API_KEY is not set.")
        self.key = settings.gemini_api_key
        self.model = settings.gemini_model
        self.timeout = settings.request_timeout

    def generate_json(self, system: str, user: str) -> dict[str, Any]:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        payload = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {
                "temperature": 0.2,
                "responseMimeType": "application/json",
                "maxOutputTokens": 1600,
            },
        }
        for attempt in range(2):
            try:
                response = httpx.post(url, params={"key": self.key}, json=payload, timeout=self.timeout)
                if response.status_code in {429, 500, 502, 503, 504} and attempt == 0:
                    time.sleep(1.5)
                    continue
                response.raise_for_status()
                data = response.json()
                candidate = (data.get("candidates") or [{}])[0]
                parts = (candidate.get("content") or {}).get("parts") or []
                text = "".join(part.get("text", "") for part in parts).strip()
                if not text:
                    raise LLMError(f"Gemini returned no text ({candidate.get('finishReason', 'empty')}).")
                return _parse_json(text)
            except httpx.HTTPStatusError as exc:
                if attempt == 0 and exc.response.status_code in {429, 500, 502, 503, 504}:
                    time.sleep(1.5)
                    continue
                raise LLMError(f"Gemini request failed ({exc.response.status_code}).") from exc
            except (httpx.HTTPError, json.JSONDecodeError, TypeError, ValueError) as exc:
                if attempt == 0:
                    time.sleep(1.5)
                    continue
                raise LLMError(f"Gemini response could not be read: {exc}") from exc
        raise LLMError("Gemini request failed.")


class OllamaLLM(LLMClient):
    def __init__(self, settings: Settings) -> None:
        self.base_url = settings.ollama_base_url
        self.model = settings.ollama_model
        self.timeout = settings.request_timeout

    def generate_json(self, system: str, user: str) -> dict[str, Any]:
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.2},
        }
        try:
            response = httpx.post(f"{self.base_url}/api/chat", json=payload, timeout=self.timeout)
            response.raise_for_status()
            text = (response.json().get("message") or {}).get("content", "").strip()
            if not text:
                raise LLMError("Ollama returned an empty response.")
            return _parse_json(text)
        except (httpx.HTTPError, TypeError, json.JSONDecodeError) as exc:
            raise LLMError(f"Ollama request failed: {exc}") from exc


class MockLLM(LLMClient):
    def __init__(self, responses: list[dict[str, Any]] | None = None) -> None:
        self.responses = list(responses or [])

    def generate_json(self, system: str, user: str) -> dict[str, Any]:
        if not self.responses:
            raise LLMError("Mock provider has no response queued.")
        return self.responses.pop(0)


def _parse_json(text: str) -> dict[str, Any]:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[-1]
        cleaned = cleaned.removesuffix("```")
    value = json.loads(cleaned)
    if not isinstance(value, dict):
        raise TypeError("Expected a JSON object.")
    return value


def get_llm(settings: Settings) -> LLMClient:
    if settings.llm_provider == "gemini":
        return GeminiLLM(settings)
    if settings.llm_provider == "ollama":
        return OllamaLLM(settings)
    if settings.llm_provider == "mock":
        return MockLLM()
    raise LLMError(f"Unknown LLM_PROVIDER: {settings.llm_provider}")
