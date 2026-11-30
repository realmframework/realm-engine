"""Provider compatibility tests for structured JSON mode, tool calling, custom pinning, and discovery."""

from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path
from typing import Any

import httpx
import pytest

from core import custom_endpoint
from core.contracts import TutorConfig
from features.tutor_agent import budget, models_discovery, providers, tool_calling


@pytest.mark.parametrize(("provider", "model", "expected_url", "is_responses"), [
    ("openai", "gpt-6.2-sol", "https://api.openai.com/v1/responses", True),
    ("openai", "chat-latest", "https://api.openai.com/v1/chat/completions", False),
    ("xai", "grok-4.7", "https://api.x.ai/v1/responses", True),
    ("kimi", "kimi-k3.1-pro", "https://api.moonshot.ai/v1/chat/completions", False),
    ("kimi", "kimi-k2.5", "https://api.moonshot.ai/v1/chat/completions", False),
    ("deepseek", "deepseek-v4-pro", "https://api.deepseek.com/chat/completions", False),
    ("gemini", "gemini-4-neon", "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", False),
    ("mistral", "mistral-large-4", "https://api.mistral.ai/v1/chat/completions", False),
    ("anthropic", "claude-haiku-5-5", "https://api.anthropic.com/v1/messages", False),
])
def test_call_provider_json_mode_matrix(
    monkeypatch: pytest.MonkeyPatch, provider: str, model: str, expected_url: str, is_responses: bool,
) -> None:
    seen: dict[str, Any] = {}

    def fake_post(url: str, json: dict[str, Any], headers: dict[str, str] | None = None, timeout: float = 30.0) -> httpx.Response:
        seen.update(url=url, body=json)
        if is_responses:
            return httpx.Response(200, json={"output": [{"type": "message", "content": [{"type": "output_text", "text": '{"answer":"ok"}'}]}]})
        if provider == "anthropic":
            return httpx.Response(200, json={"content": [{"type": "text", "text": '{"answer":"ok"}'}]})
        if provider == "mistral":
            return httpx.Response(200, json={"choices": [{"message": {"content": [{"type": "thinking", "thinking": [{"type": "text", "text": "t"}]}, {"type": "text", "text": '{"answer":"ok"}'}]}}]})
        return httpx.Response(200, json={"choices": [{"message": {"content": '{"answer":"ok"}'}}]})

    monkeypatch.setattr(httpx, "post", fake_post)
    cfg = TutorConfig.model_validate({"provider": provider, "model": model, "api_key": "k", "reasoning_effort": "medium"})
    out = providers.call_provider([{"role": "system", "content": "Output JSON."}, {"role": "user", "content": "Hi"}], cfg)
    assert out == '{"answer":"ok"}' and seen["url"] == expected_url
    if is_responses:
        assert seen["body"]["text"] == {"format": {"type": "json_object"}} and "temperature" not in seen["body"]
    if provider == "kimi" and model == "kimi-k3.1-pro":
        assert seen["body"]["reasoning_effort"] == "high" and "temperature" not in seen["body"]
    if provider == "kimi" and model == "kimi-k2.5":
        assert "temperature" not in seen["body"] and "reasoning_effort" not in seen["body"]
    if provider == "openai" and model == "chat-latest":
        assert "max_completion_tokens" in seen["body"] and "temperature" not in seen["body"]


def test_tool_calling_auto_responses_mistral_ids_anthropic_and_local_fallback(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(budget, "BUDGET_FILE", tmp_path / "budget.json")
    seen: list[tuple[str, dict[str, Any]]] = []

    def handler(req: httpx.Request) -> httpx.Response:
        seen.append((str(req.url), json.loads(req.content)))
        if str(req.url).endswith("/responses"):
            return httpx.Response(200, json={"status": "completed", "output": [{"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": "Done"}]}]})
        if "anthropic" in str(req.url):
            return httpx.Response(200, json={"content": [{"type": "text", "text": "Done"}]})
        if "11434" in str(req.url):
            return httpx.Response(400, json={"error": "model does not support tools"})
        return httpx.Response(200, json={"choices": [{"message": {"role": "assistant", "content": "Done"}}]})

    orig_client = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: orig_client(transport=httpx.MockTransport(handler), **kw))

    # 1. OpenAI GPT-6.2 automatically uses /v1/responses even outside browser mode
    asyncio.run(tool_calling.call_model_with_tools([{"role": "user", "content": "hi"}], [], TutorConfig(provider="openai", model="gpt-6.2-astra", api_key="k")))
    assert seen[0][0] == "https://api.openai.com/v1/responses"

    # 2. Anthropic Claude 5.5 omits empty system & omits temperature
    asyncio.run(tool_calling.call_model_with_tools([{"role": "user", "content": "hi"}], [], TutorConfig(provider="anthropic", model="claude-haiku-5-5", api_key="k")))
    assert seen[1][0] == "https://api.anthropic.com/v1/messages" and "system" not in seen[1][1] and "temperature" not in seen[1][1]

    # 3. Mistral rewrites non-9-char IDs deterministically & backfills tool name
    m_msgs = [
        {"role": "user", "content": "read"},
        {"role": "assistant", "content": "", "tool_calls": [{"id": "auto_verify_1", "type": "function", "function": {"name": "read_file", "arguments": "{}"}}]},
        {"role": "tool", "tool_call_id": "auto_verify_1", "content": "ok"},
    ]
    asyncio.run(tool_calling.call_model_with_tools(m_msgs, [], TutorConfig(provider="mistral", model="mistral-large-4", api_key="k")))
    sent_m = seen[2][1]["messages"]
    mid = sent_m[1]["tool_calls"][0]["id"]
    assert re.match(r"^[a-zA-Z0-9]{9}$", mid) and sent_m[2]["tool_call_id"] == mid and sent_m[2]["name"] == "read_file"

    # 4. Ollama model rejecting native tools returns tools_unsupported=True for local fallback
    tools = [{"type": "function", "function": {"name": "read_file", "parameters": {"type": "object", "properties": {}}}}]
    res = asyncio.run(tool_calling.call_model_with_tools([{"role": "user", "content": "hi"}], tools, TutorConfig(provider="ollama", model="gemma2:9b")))
    assert res == {"tools_unsupported": True}


def test_discovery_filters_2026_non_chat_models_and_custom_pinning_wired() -> None:
    filtered = models_discovery.filter_chat_models([
        "claude-haiku-5-5", "gpt-6.2-astra", "gemini-4-neon", "grok-4.7", "kimi-k3.1-pro", "deepseek-v4", "mistral-large-4",
        "gemini-nano-banana-2.1", "gemini-3.1-flash-image", "grok-imagine-image", "grok-imagine-video",
        "genie-4", "voxtral-mini", "lyria-2", "gemini-2.5-flash-live", "gemini-decision-1", "mistral-ocr-latest",
    ])
    assert filtered == ["claude-haiku-5-5", "gpt-6.2-astra", "gemini-4-neon", "grok-4.7", "kimi-k3.1-pro", "deepseek-v4", "mistral-large-4"]
    assert tool_calling._ce.pin_custom_url is custom_endpoint.pin_custom_url
