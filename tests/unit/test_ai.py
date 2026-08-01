import io
import json

import pytest

from mbauto.infrastructure.ai import AIConfigurationError, OpenAICompatibleAI


def test_ai_fails_locally_when_api_key_is_missing(monkeypatch):
    monkeypatch.delenv("MBAUTO_AI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    def reject_network_request(*_args, **_kwargs):
        raise AssertionError("network access must not occur without an API key")

    monkeypatch.setattr("urllib.request.urlopen", reject_network_request)
    adapter = OpenAICompatibleAI(
        {"ai_provider": "openai", "ai_model": "gpt-demo", "ai_api_key": ""}
    )

    with pytest.raises(AIConfigurationError, match="API key is not configured"):
        adapter.generate_draft("Synthetic blue jacket")


def test_ai_uses_configured_provider_model_and_returns_draft(monkeypatch):
    monkeypatch.setenv("MBAUTO_AI_API_KEY", "demo-key")
    captured = {}

    def respond(request, timeout):
        captured["url"] = request.full_url
        captured["headers"] = dict(request.header_items())
        captured["body"] = json.loads(request.data)
        captured["timeout"] = timeout
        return io.BytesIO(
            json.dumps(
                {"choices": [{"message": {"content": "  Synthetic catalog draft  "}}]}
            ).encode("utf-8")
        )

    monkeypatch.setattr("urllib.request.urlopen", respond)
    adapter = OpenAICompatibleAI(
        {
            "ai_provider": "demo-compatible",
            "ai_model": "demo-model",
            "ai_base_url": "https://example.invalid/v1/",
            "ai_timeout_seconds": 7,
        }
    )

    assert adapter.generate_draft("  Blue synthetic jacket  ") == "Synthetic catalog draft"
    assert captured == {
        "body": {
            "messages": [{"content": "Blue synthetic jacket", "role": "user"}],
            "model": "demo-model",
        },
        "headers": {
            "Authorization": "Bearer demo-key",
            "Content-type": "application/json",
            "User-agent": "MBAuto/0.1 (demo-compatible)",
        },
        "timeout": 7.0,
        "url": "https://example.invalid/v1/chat/completions",
    }
