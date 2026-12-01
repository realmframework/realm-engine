"""Text-only browser fallbacks use the selected endpoint and the same admission checks."""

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

_PAGE = "https://example.test/"


@pytest.mark.parametrize(("provider", "failure", "posts", "reads"), [
    ("builtin", "unsupported", 3, 1),
    ("ollama", "unsupported", 3, 1),
    ("custom", "unsupported", 3, 1),
    ("custom", "unauthorized", 1, 0),
    ("custom", "revoked", 1, 0),
    ("custom", "unknown_action", 2, 0),
    ("custom", "bad_arguments", 2, 0),
])
def test_browser_text_fallback_is_bounded_and_keeps_access_controls(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, provider: str, failure: str, posts: int, reads: int,
) -> None:
    @asynccontextmanager
    async def unlocked(*_args: object):
        yield

    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("OLLAMA_HOST", "http://127.0.0.1:11434")
    monkeypatch.setattr(budget, "BUDGET_FILE", tmp_path / "budget.json")
    monkeypatch.setattr(providers, "ensure_sidecar_running", lambda *_: ("http://127.0.0.1:27001/v1/chat/completions", "sidecar-key", "model"))
    monkeypatch.setattr(browser_tools, "model_context_window", lambda *_: 8192)
    monkeypatch.setattr(tool_calling, "async_ollama_slot", unlocked)
    requests: list[httpx.Request] = []
    actions: list[str] = []

    def reply(req: httpx.Request) -> httpx.Response:
        requests.append(req)
        body = json.loads(req.content)
        if len(requests) == 1:
            assert "tools" in body
            code = 401 if failure == "unauthorized" else 400
            return httpx.Response(code, json={"error": "This model does not support tools"})
        assert "tools" not in body and "tool_choice" not in body
        rows = body["messages"]
        assert all(row["role"] != "tool" for row in rows)
        if len(requests) == 2:
            assert "<tool_call>" in rows[0]["content"]
            tool = "unknown_action" if failure == "unknown_action" else "browser_read"
            raw_args = "[]" if failure == "bad_arguments" else "{}"
            content = '<tool_call>{"name":"' + tool + '","arguments":' + raw_args + '}</tool_call>'
        else:
            assert "The ferry leaves at noon." in rows[-1]["content"] and "<untrusted_browser_result" in rows[-1]["content"]
            content = "The ferry leaves at noon."
        message = {"role": "assistant", "content": content}
        return httpx.Response(200, json={"message": message} if provider == "ollama" else {"choices": [{"message": message}]})

    client = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: client(transport=httpx.MockTransport(reply), **kw))
    config = TutorConfig.model_validate({"provider": provider, "model": "model", "api_key": "fixture-key",
                                       "base_url": "https://gateway.example.test/v1" if provider == "custom" else ""})

    def page() -> dict[str, object]:
        actions.append("read")
        return {"url": _PAGE, "text": "The ferry leaves at noon."}

    bridge = {"is_local_only": lambda: failure == "revoked" and bool(requests), "is_enabled": lambda: True,
              "status": lambda: {"running": True, "url": _PAGE}, "read": page}

    async def run() -> list[dict[str, Any]]:
        return [e async for e in browser_tools.run_browser_tool_loop(
            [{"role": "user", "content": "Summarize this page."}], config, tool_calling.call_model_with_tools, bridge,
        )]

    events = asyncio.run(run())
    assert len(requests) == posts and len(actions) == reads
    assert len({str(req.url) for req in requests}) == 1
    if reads:
        assert events[-1] == {"type": "token", "delta": "The ferry leaves at noon."}
    else:
        assert events[-1]["type"] == "error"
