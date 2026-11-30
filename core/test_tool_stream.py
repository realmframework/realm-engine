"""Verify live token + thinking + native tool-call streaming across all 4 wire protocols."""

from __future__ import annotations

import asyncio
import json
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import httpx
import pytest

from core import tool_stream as ts
from core.contracts import TutorConfig
from features.tutor_agent import budget, tool_calling

_TOOLS = [{"type": "function", "function": {"name": "browser_open", "description": "Open URL", "parameters": {"type": "object", "properties": {"url": {"type": "string"}}, "required": ["url"]}}}]


def _sse(*frames: dict[str, Any], done: bool = True) -> bytes:
    lines = [f"data: {json.dumps(f)}\n\n" for f in frames]
    if done:
        lines.append("data: [DONE]\n\n")
    return "".join(lines).encode("utf-8")


def _ndjson(*frames: dict[str, Any]) -> bytes:
    return "".join(json.dumps(f) + "\n" for f in frames).encode("utf-8")


def _setup_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, handler: Any) -> None:
    @asynccontextmanager
    async def unlocked(*_a: object):
        yield

    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("OLLAMA_HOST", "http://127.0.0.1:11434")
    monkeypatch.setattr(budget, "BUDGET_FILE", tmp_path / "budget.json")
    monkeypatch.setattr(tool_calling, "async_ollama_slot", unlocked)
    orig = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: orig(transport=httpx.MockTransport(handler), **kw))


@pytest.mark.parametrize(("provider", "model", "ctype", "raw_body", "expected_text", "expected_think", "expected_url"), [
    (
        "deepseek", "deepseek-flash", "text/event-stream",
        _sse(
            {"choices": [{"delta": {"reasoning_content": "Check "}}]},
            {"choices": [{"delta": {"reasoning_content": "site."}}]},
            {"choices": [{"delta": {"content": "Hello "}}]},
            {"choices": [{"delta": {"content": "world!"}}]},
            {"choices": [], "usage": {"prompt_tokens": 12, "completion_tokens": 6}},
        ),
        "Hello world!", "Check site.", "",
    ),
    (
        "gemini", "gemini-4-neon", "text/event-stream",
        _sse(
            {"choices": [{"delta": {"tool_calls": [{"index": 0, "id": "gc1", "type": "function", "function": {"name": "browser_open", "arguments": '{"url":'}, "extra_content": {"google": {"thought_signature": "sig-42"}}}]}}]},
            {"choices": [{"delta": {"tool_calls": [{"index": 0, "function": {"arguments": '"https://niflheimrecords.de"}'}}]}}]},
        ),
        "", "", "https://niflheimrecords.de",
    ),
    (
        "openai", "gpt-6.1-terra", "text/event-stream",
        _sse(
            {"type": "response.reasoning_summary_text.delta", "delta": "Plan."},
            {"type": "response.output_item.added", "item": {"type": "function_call", "call_id": "rc1", "name": "browser_open"}},
            {"type": "response.completed", "response": {"status": "completed", "output": [
                {"type": "reasoning", "id": "rs_1", "summary": [], "encrypted_content": "enc_1"},
                {"type": "function_call", "id": "fc_1", "call_id": "rc1", "name": "browser_open", "arguments": '{"url":"https://niflheimrecords.de"}', "status": "completed"},
            ], "usage": {"input_tokens": 20, "output_tokens": 8}}},
            done=False,
        ),
        "", "Plan.", "https://niflheimrecords.de",
    ),
    (
        "anthropic", "claude-opus-5-5", "text/event-stream",
        _sse(
            {"type": "message_start", "message": {"usage": {"input_tokens": 18, "cache_read_input_tokens": 4}}},
            {"type": "content_block_delta", "index": 0, "delta": {"type": "thinking_delta", "thinking": "Thinking."}},
            {"type": "content_block_start", "index": 1, "content_block": {"type": "tool_use", "id": "tu_1", "name": "browser_open"}},
            {"type": "content_block_delta", "index": 1, "delta": {"type": "input_json_delta", "partial_json": '{"url":"https://'}},
            {"type": "content_block_delta", "index": 1, "delta": {"type": "input_json_delta", "partial_json": 'niflheimrecords.de"}'}},
            {"type": "message_delta", "usage": {"output_tokens": 9}},
            done=False,
        ),
        "", "Thinking.", "https://niflheimrecords.de",
    ),
    (
        "ollama", "qwen3.5:4b", "application/x-ndjson",
        _ndjson(
            {"message": {"role": "assistant", "thinking": "Local.", "content": "Answer "}, "done": False},
            {"message": {"role": "assistant", "content": "ready."}, "done": True, "prompt_eval_count": 15, "eval_count": 5},
        ),
        "Answer ready.", "Local.", "",
    ),
])
def test_streaming_tool_transport_across_all_four_protocols(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, provider: str, model: str,
    ctype: str, raw_body: bytes, expected_text: str, expected_think: str, expected_url: str,
) -> None:
    seen_stream_flag: list[object] = []

    def handler(req: httpx.Request) -> httpx.Response:
        seen_stream_flag.append(json.loads(req.content).get("stream"))
        return httpx.Response(200, headers={"content-type": ctype}, content=raw_body)

    _setup_env(monkeypatch, tmp_path, handler)
    deltas: list[tuple[str, str]] = []

    async def on_delta(kind: str, chunk: str) -> None:
        deltas.append((kind, chunk))

    cfg = TutorConfig(provider=provider, model=model, api_key="k")  # type: ignore[arg-type]
    parsed = asyncio.run(tool_calling.call_model_with_tools([{"role": "user", "content": "test"}], _TOOLS, cfg, on_delta=on_delta))
    assert seen_stream_flag == [True]
    streamed_tokens = "".join(c for k, c in deltas if k == "token")
    streamed_think = "".join(c for k, c in deltas if k == "thinking")
    assert streamed_tokens == expected_text and streamed_think == expected_think
    if expected_text:
        assert parsed.get("streamed") is True and parsed["text"] == expected_text
    if expected_think:
        assert parsed.get("thinking_streamed") is True
    if expected_url:
        assert parsed["tool_calls"][0]["name"] == "browser_open"
        assert parsed["tool_calls"][0]["arguments"]["url"] == expected_url
        if provider == "gemini":
            assert parsed["tool_calls"][0]["gemini_thought_signature"] == "sig-42"
        if provider == "openai":
            assert any(item.get("encrypted_content") == "enc_1" for item in parsed["responses_items"])


def test_tool_stream_enforces_bounds_and_scrubs_errors() -> None:
    st = ts.new_stream_state("openai_chat", "openai")
    with pytest.raises(ValueError, match="output limit"):
        ts.feed_stream_frame(st, {"choices": [{"delta": {"content": "x" * 131_073}}]})
    st2 = ts.new_stream_state("openai_chat", "openai")
    with pytest.raises(ValueError, match="too many tool calls"):
        ts.feed_stream_frame(st2, {"choices": [{"delta": {"tool_calls": [{"index": i, "id": f"c{i}", "function": {"name": "f", "arguments": "{}"}} for i in range(33)]}}]})
    st3 = ts.new_stream_state("responses", "openai")
    with pytest.raises(ValueError) as exc:
        ts.feed_stream_frame(st3, {"type": "response.failed", "response": {"error": {"message": "bad key sk-secret12345678901234567890"}}})
    assert "sk-secret" not in str(exc.value)
