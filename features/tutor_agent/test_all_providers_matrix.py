"""Parametrized 10-provider × 2026-model streaming SSE compatibility matrix."""

from __future__ import annotations

import asyncio
import json
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import httpx
import pytest

from core.contracts import TutorConfig
from features.tutor_agent import budget, providers, streaming


def _sse_body(provider: str, is_responses: bool) -> bytes:
    if provider == "ollama":
        return b'{"message":{"content":"ok","thinking":"plan"},"done":false}\n{"done":true,"prompt_eval_count":9,"eval_count":4}\n'
    if provider == "anthropic":
        return (
            b'data: {"type":"message_start","message":{"usage":{"input_tokens":10}}}\n'
            b'data: {"type":"content_block_delta","delta":{"type":"thinking_delta","thinking":"plan"}}\n'
            b'data: {"type":"content_block_delta","delta":{"type":"text_delta","text":"ok"}}\n'
            b'data: {"type":"message_delta","usage":{"output_tokens":5}}\n'
        )
    if is_responses:
        return (
            b'data: {"type":"response.reasoning_summary_text.delta","delta":"plan"}\n'
            b'data: {"type":"response.output_text.delta","delta":"ok"}\n'
            b'data: {"type":"response.completed","response":{"usage":{"input_tokens":12,"output_tokens":6,"input_tokens_details":{"cached_tokens":2}}}}\n'
        )
    if provider == "mistral":
        return b'data: {"choices":[{"delta":{"content":[{"type":"thinking","thinking":[{"type":"text","text":"plan"}]},{"type":"text","text":"ok"}]}}]}\ndata: [DONE]\n'
    return b'data: {"choices":[{"delta":{"reasoning_content":"plan","content":"ok"}}]}\ndata: {"choices":[],"usage":{"prompt_tokens":8,"completion_tokens":3}}\ndata: [DONE]\n'


@pytest.mark.parametrize(("provider", "model", "expected_url", "expect_temp", "expected_effort", "is_responses"), [
    ("openai", "gpt-6.2-astra", "https://api.openai.com/v1/responses", False, "medium", True),
    ("openai", "gpt-6.1-terra", "https://api.openai.com/v1/responses", False, "medium", True),
    ("openai", "gpt-5-pro", "https://api.openai.com/v1/responses", False, "medium", True),
    ("openai", "chat-latest", "https://api.openai.com/v1/chat/completions", False, None, False),
    ("openai", "gpt-4.1", "https://api.openai.com/v1/chat/completions", True, None, False),
    ("xai", "grok-4.7", "https://api.x.ai/v1/responses", False, "medium", True),
    ("xai", "grok-4.3", "https://api.x.ai/v1/responses", False, "medium", True),
    ("xai", "grok-3-mini", "https://api.x.ai/v1/chat/completions", True, "high", False),
    ("xai", "grok-4-1-fast-non-reasoning", "https://api.x.ai/v1/chat/completions", True, None, False),
    ("anthropic", "claude-haiku-5-5", "https://api.anthropic.com/v1/messages", False, None, False),
    ("anthropic", "claude-opus-4-6", "https://api.anthropic.com/v1/messages", True, None, False),
    ("kimi", "kimi-k3.1-pro", "https://api.moonshot.ai/v1/chat/completions", False, "high", False),
    ("kimi", "kimi-k2.5", "https://api.moonshot.ai/v1/chat/completions", False, None, False),
    ("deepseek", "deepseek-v4-pro", "https://api.deepseek.com/chat/completions", False, "medium", False),
    ("deepseek", "deepseek-flash", "https://api.deepseek.com/chat/completions", False, "medium", False),
    ("deepseek", "deepseek-chat", "https://api.deepseek.com/chat/completions", True, None, False),
    ("gemini", "gemini-4-neon", "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", False, "medium", False),
    ("gemini", "gemini-3.8-flash", "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", True, "medium", False),
    ("mistral", "mistral-large-4", "https://api.mistral.ai/v1/chat/completions", True, "medium", False),
    ("mistral", "ministral-14b-2512", "https://api.mistral.ai/v1/chat/completions", True, None, False),
    ("builtin", "compact-qwen35-4b", "http://127.0.0.1:28123/v1/chat/completions", True, None, False),
    ("ollama", "qwen3:8b", "http://127.0.0.1:11434/api/chat", True, None, False),
    ("custom", "local-llm", "http://127.0.0.1:1234/v1/chat/completions", True, None, False),
])
def test_all_10_providers_stream_matrix(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, provider: str, model: str,
    expected_url: str, expect_temp: bool, expected_effort: str | None, is_responses: bool,
) -> None:
    @asynccontextmanager
    async def unlocked(*_a: object):
        yield

    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("OLLAMA_HOST", "http://127.0.0.1:11434")
    monkeypatch.setattr(budget, "BUDGET_FILE", tmp_path / "budget.json")
    monkeypatch.setattr(providers, "ensure_sidecar_running", lambda *_: ("http://127.0.0.1:28123/v1/chat/completions", "tok", model))
    monkeypatch.setattr(streaming, "async_ollama_slot", unlocked)
    seen: dict[str, Any] = {}

    def handler(req: httpx.Request) -> httpx.Response:
        seen["url"], seen["body"] = str(req.url), json.loads(req.content)
        return httpx.Response(200, content=_sse_body(provider, is_responses))

    orig_client = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: orig_client(transport=httpx.MockTransport(handler), **kw))
    cfg = TutorConfig.model_validate({
        "provider": provider, "model": model, "api_key": "fixture-key", "reasoning_effort": "medium",
        "base_url": "http://127.0.0.1:1234/v1" if provider == "custom" else "",
    })

    async def _run() -> list[dict[str, object]]:
        return [ev async for ev in streaming.stream_messages_events([{"role": "user", "content": "Hello"}], cfg)]

    events = asyncio.run(_run())
    assert seen["url"] == expected_url
    body = seen["body"]
    assert ("temperature" in (body.get("options") or body)) is expect_temp
    if provider == "anthropic":
        assert "system" not in body
    if is_responses:
        assert body["reasoning"] == {"effort": expected_effort} and body["stream"] is True
    else:
        assert body.get("reasoning_effort") == expected_effort
    if provider == "openai" and model == "chat-latest":
        assert "max_completion_tokens" in body and "max_tokens" not in body
    assert any(e.get("type") == "thinking" and e.get("delta") == "plan" for e in events)
    assert any(e.get("type") == "token" and e.get("delta") == "ok" for e in events)
    assert events[-1]["type"] == "meta"


def test_responses_stream_inband_failed_frame_emits_error(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(budget, "BUDGET_FILE", tmp_path / "budget.json")
    body = b'data: {"type":"response.failed","response":{"error":{"message":"server_error sk-secret-999"}}}\n'
    orig_client = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: orig_client(transport=httpx.MockTransport(lambda _r: httpx.Response(200, content=body)), **kw))
    cfg = TutorConfig(provider="openai", model="gpt-6.2-astra", api_key="k")

    async def _run() -> list[dict[str, object]]:
        return [ev async for ev in streaming.stream_messages_events([{"role": "user", "content": "Hi"}], cfg)]

    events = asyncio.run(_run())
    assert len(events) == 1 and events[0]["type"] == "error" and "server_error" in str(events[0]["detail"])
    assert "sk-secret-999" not in str(events[0]["detail"])
