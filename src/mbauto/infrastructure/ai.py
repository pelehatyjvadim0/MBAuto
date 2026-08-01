"""Optional OpenAI-compatible adapter for catalog draft text."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from collections.abc import Mapping
from typing import Any


class AIError(RuntimeError):
    """Base error shown by the local UI for AI failures."""


class AIConfigurationError(AIError):
    """Raised before network access when AI settings are incomplete."""


class OpenAICompatibleAI:
    """Small text-generation port using an OpenAI-compatible HTTP API."""

    def __init__(self, settings: Mapping[str, Any]) -> None:
        self.provider = str(settings.get("ai_provider", "openai")).strip() or "openai"
        self.model = str(settings.get("ai_model", "gpt-4.1-mini")).strip() or "gpt-4.1-mini"
        default_url = "https://api.openai.com/v1"
        self.base_url = str(settings.get("ai_base_url", default_url)).rstrip("/")
        self._settings_key = str(settings.get("ai_api_key", "")).strip()
        self.timeout = float(settings.get("ai_timeout_seconds", 30))

    def generate_draft(self, prompt: str) -> str:
        api_key = (
            os.environ.get("MBAUTO_AI_API_KEY", "").strip()
            or os.environ.get("OPENAI_API_KEY", "").strip()
            or self._settings_key
        )
        if not api_key:
            raise AIConfigurationError(
                "API key is not configured. Add it in Settings or set MBAUTO_AI_API_KEY."
            )
        if not prompt.strip():
            raise AIConfigurationError("A product description is required for an AI draft.")

        payload = json.dumps(
            {
                "model": self.model,
                "messages": [{"role": "user", "content": prompt.strip()}],
            }
        ).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=payload,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "User-Agent": f"MBAuto/0.1 ({self.provider})",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                result = json.load(response)
        except (OSError, urllib.error.HTTPError, json.JSONDecodeError) as error:
            raise AIError(f"AI request failed: {error}") from error

        try:
            text = result["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as error:
            raise AIError("AI provider returned an invalid response.") from error
        if not isinstance(text, str) or not text.strip():
            raise AIError("AI provider returned an empty response.")
        return text.strip()
