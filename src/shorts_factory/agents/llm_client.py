from __future__ import annotations

import json
import os
import re
from typing import Any

import httpx

from shorts_factory.config import LLMSettings


class LLMNotConfiguredError(RuntimeError):
    """Raised when an LLM call is attempted under manual_batch mode or missing API key."""


def _extract_json_block(raw: str) -> dict[str, Any]:
    text = raw.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.DOTALL)
    if fence_match:
        text = fence_match.group(1)
    else:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            text = text[start : end + 1]
    return json.loads(text)


class LLMClient:
    """Provider-agnostic JSON-first LLM client (Ollama local | Gemini | OpenAI-compatible)."""

    def __init__(self, settings: LLMSettings) -> None:
        self.settings = settings

    def generate_json(self, system_prompt: str, user_prompt: str, temperature: float = 0.6) -> dict[str, Any]:
        provider = self.settings.provider
        if provider == "manual_batch":
            raise LLMNotConfiguredError(
                "Profile is set to 'manual_batch' ($0 manual / AI chat workflow). "
                "Generate JSON episodes into channels/<slug>/queue/ or switch to 'ollama'/'gemini'/'openai' profile."
            )
        if provider == "ollama":
            return self._call_ollama(system_prompt, user_prompt, temperature)
        if provider == "gemini":
            return self._call_gemini(system_prompt, user_prompt, temperature)
        if provider == "openai":
            return self._call_openai(system_prompt, user_prompt, temperature)
        raise ValueError(f"Unsupported LLM provider: {provider}")

    def _call_ollama(self, system_prompt: str, user_prompt: str, temperature: float) -> dict[str, Any]:
        base = (self.settings.base_url or "http://127.0.0.1:11434").rstrip("/")
        payload = {
            "model": self.settings.model,
            "stream": False,
            "format": "json",
            "options": {"temperature": temperature},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        with httpx.Client(timeout=180.0) as client:
            resp = client.post(f"{base}/api/chat", json=payload)
            resp.raise_for_status()
            content = resp.json()["message"]["content"]
        return _extract_json_block(content)

    def _call_gemini(self, system_prompt: str, user_prompt: str, temperature: float) -> dict[str, Any]:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise LLMNotConfiguredError("Set GEMINI_API_KEY in .env to use the gemini provider.")
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.settings.model}:generateContent?key={api_key}"
        )
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": temperature,
                "responseMimeType": "application/json",
            },
        }
        with httpx.Client(timeout=120.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        return _extract_json_block(text)

    def _call_openai(self, system_prompt: str, user_prompt: str, temperature: float) -> dict[str, Any]:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise LLMNotConfiguredError("Set OPENAI_API_KEY in .env to use the openai provider.")
        base = (self.settings.base_url or "https://api.openai.com/v1").rstrip("/")
        payload = {
            "model": self.settings.model,
            "temperature": temperature,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        headers = {"Authorization": f"Bearer {api_key}"}
        with httpx.Client(timeout=120.0) as client:
            resp = client.post(f"{base}/chat/completions", json=payload, headers=headers)
            resp.raise_for_status()
            text = resp.json()["choices"][0]["message"]["content"]
        return _extract_json_block(text)
