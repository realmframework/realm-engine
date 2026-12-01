"""Exercise each native browser chat protocol over the real transport adapter."""

import asyncio
import json
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import httpx
import pytest

from core import browser_tools
from core.contracts import TutorConfig
from features.tutor_agent import budget, providers, tool_calling

_TEST_URL = "https://example.test/"
_REASONING = "  Read before answering.  "
_SIGNATURE = "opaque-google-tool-signature"
_ASK = "Summarize this page."


def _provider_reply(provider: str, native_calls: list[dict[str, Any]], final: bool) -> dict[str, Any]:
    answer = "A catalog of historic maps." if final else ""
    if provider == "anthropic":
        blocks = [{"type": "tool_use", "id": c["id"], "name": c["function"]["name"], "input": {}} for c in native_calls]
        return {"content": [{"type": "text", "text": answer}] if final else blocks}
    if provider == "ollama":
        calls = [{"type": "function", "function": {**c["function"], "arguments": {}}} for c in native_calls]
        return {"message": {"role": "assistant", "content": answer, "thinking": _REASONING, "tool_calls": [] if final else calls}}
    content: str | list[dict[str, Any]] = answer
    if provider == "mistral":
        content = [{"type": "thinking", "thinking": [{"type": "text", "text": _REASONING}]}, {"type": "text", "text": answer}]
    msg: dict[str, Any] = {"role": "assistant", "content": content, "tool_calls": [] if final else native_calls}
    if provider in {"kimi", "deepseek"}:
        msg["reasoning_content"] = _REASONING
    return {"choices": [{"message": msg}]}


@pytest.mark.parametrize(("provider", "model", "target"), [
    ("openai", "gpt-4.1", "https://api.openai.com/v1/chat/completions"),
    ("kimi", "kimi-k3.1-pro", "https://api.moonshot.ai/v1/chat/completions"),
    ("deepseek", "deepseek-v4-pro", "https://api.deepseek.com/chat/completions"),
    ("gemini", "gemini-4-neon", "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"),
    ("anthropic", "claude-opus-5-5", "https://api.anthropic.com/v1/messages"),
    ("xai", "grok-4-1-fast-non-reasoning", "https://api.x.ai/v1/chat/completions"),
    ("mistral", "mistral-large-4", "https://api.mistral.ai/v1/chat/completions"),
    ("builtin", "compact-qwen35-4b", "http://127.0.0.1:29001/v1/chat/completions"),
    ("ollama", "qwen3.5:4b", "http://127.0.0.1:11434/api/chat"),
    ("custom", "gateway-model", "https://gateway.example.test/v1/chat/completions"),
])
def test_browser_provider_keeps_tools_paired(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, provider: str, model: str, target: str,
) -> None:
    @asynccontextmanager
    async def unlocked(*_args: object):
        yield

    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("OLLAMA_HOST", "http://127.0.0.1:11434")
    monkeypatch.setattr(budget, "BUDGET_FILE", tmp_path / "budget.json")
    monkeypatch.setattr(providers, "ensure_sidecar_running", lambda *_: (target, "fixture-key", model))
    monkeypatch.setattr(browser_tools, "model_context_window", lambda *_: 8192)
    monkeypatch.setattr(tool_calling, "async_ollama_slot", unlocked)

    tool = {"type": "function", "id": "test00001", "function": {"name": "browser_read", "arguments": " { } "}}
    calls = [tool]
    if provider == "gemini":
        tool["extra_content"] = {"google": {"thought_signature": _SIGNATURE}, "ignored": "outside the protocol"}
    if provider == "anthropic":
        calls.append({**tool, "id": "test00002"})

    bodies: list[dict[str, Any]] = []

    def respond(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == target
        if provider == "anthropic":
            assert request.headers["x-api-key"] == "fixture-key"
        elif provider != "ollama":
            assert request.headers["authorization"] == "Bearer fixture-key"
        body = json.loads(request.content)
        assert body["model"] == model
        assert "tools" in body and len(body["tools"]) == 4
        if provider == "anthropic":
            assert "temperature" not in body and "input_schema" in body["tools"][0]
        if provider == "kimi":
            assert body["reasoning_effort"] == "high" and "temperature" not in body
        if provider == "deepseek":
            assert body["reasoning_effort"] == "medium" and "temperature" not in body
        bodies.append(body)
        return httpx.Response(200, json=_provider_reply(provider, calls, len(bodies) > 1))

    client = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: client(transport=httpx.MockTransport(respond), **kw))
    config = TutorConfig.model_validate({"provider": provider, "model": model, "api_key": "fixture-key",
                                       "base_url": "https://gateway.example.test/v1" if provider == "custom" else "",
                                       "reasoning_effort": "medium"})
    reads: list[str] = []

    def page() -> dict[str, object]:
        reads.append(_TEST_URL)
        return {"url": _TEST_URL, "text": "A catalog of historic maps.", "title": "Maps"}

    bridge = {"status": lambda: {"running": True, "url": _TEST_URL}, "is_local_only": lambda: False,
              "is_enabled": lambda: True, "read": page}
    messages = [{"role": "user", "content": "What did we discuss?"}, {"role": "assistant", "content": "Maps."},
                {"role": "user", "content": _ASK}]

    async def run() -> list[dict[str, Any]]:
        return [e async for e in browser_tools.run_browser_tool_loop(messages, config, tool_calling.call_model_with_tools, bridge)]

    events = asyncio.run(run())
    assert len(bodies) == 2 and len(reads) == len(calls)
    assert events[-1] == {"type": "token", "delta": "A catalog of historic maps."}
    messages_sent = bodies[1]["messages"]
    assistant, result = messages_sent[-2:]
    if provider == "anthropic":
        assert result["role"] == "user" and [item["tool_use_id"] for item in result["content"]] == ["test00001", "test00002"]
    elif provider == "ollama":
        assert assistant["tool_calls"][0]["function"]["arguments"] == {}
        assert assistant["thinking"] == _REASONING and result["tool_name"] == "browser_read"
    else:
        sent_tool = assistant["tool_calls"][0]
        assert sent_tool["id"] == result["tool_call_id"] == "test00001"
        assert sent_tool["function"]["arguments"] == " { } "
        if provider == "gemini":
            assert sent_tool["extra_content"] == {"google": {"thought_signature": _SIGNATURE}}
            assert _SIGNATURE not in json.dumps(events)
        if provider in {"kimi", "deepseek"}:
            assert assistant["reasoning_content"] == _REASONING
            assert "assistant: Maps." in messages_sent[-3]["content"]
        if provider == "mistral":
            assert result["name"] == "browser_read" and assistant["content"][0]["type"] == "thinking"
