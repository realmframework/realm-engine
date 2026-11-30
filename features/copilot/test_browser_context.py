"""Exercise the live Copilot browser loop with a 4,096-token local model budget."""

from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core import browser_tools
from core.contracts import WorkspaceConfig
from features.copilot import router

_SEARCH = "https://example.com/search?q=records"
_STORE = "https://example.com/shop?category=vinyl&sort=recent"
_CHALLENGE = "https://www.google.com/sorry/index"


def _client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, tools: Any, bridge: browser_tools.BrowserBridge) -> TestClient:
    monkeypatch.setattr(browser_tools, "model_context_window", lambda *_: 4096)
    cfg = WorkspaceConfig(knowledge_dir="", active_dirs=[], strict_local_only=False)
    app = FastAPI()
    app.include_router(router.build_router(lambda: cfg, None, lambda: tmp_path, call_tools=tools, browser_bridge=bridge))  # type: ignore[arg-type]
    return TestClient(app)


def _call(name: str, number: int, **args: object) -> dict[str, object]:
    return {"tool_calls": [{"id": f"call-{number}", "name": name, "arguments": args}]}


def _request(client: TestClient) -> str:
    response = client.post("/api/copilot/chat/stream", json={
        "model": "compact-qwen35-4b", "provider": "builtin", "agent_id": "saga",
        "context": {"view": "file", "filename": "Unrelated", "doc_content": "UNRELATED " * 1400},
        "messages": [
            {"role": "user", "content": "Old question " * 210},
            {"role": "assistant", "content": "Old answer " * 210},
            {"role": "user", "content": "Use the browser to find and summarize the record shop."},
        ],
    })
    assert response.status_code == 200
    return response.text


def test_compact_copilot_keeps_recent_browser_evidence_and_retries_context_only(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    visits: list[str] = []
    model_calls: list[list[dict[str, Any]]] = []

    def navigate(url: str) -> dict[str, object]:
        visits.append(url)
        headline = "Records Search" if url == _SEARCH else "This shop sells used vinyl."
        return {
            "url": url, "title": headline, "text": headline + " " + "音楽・レコード " * 530,
            "targets": [{"index": 1, "label": "Record shop", "href": "/shop?category=vinyl&sort=recent"}],
        }

    async def tools(messages: list[dict[str, Any]], _tools: list[dict[str, Any]], _cfg: object, **kw: Any) -> dict[str, object]:
        model_calls.append(messages)
        assert kw["max_tokens"] < 1000
        assert "Use the browser to find" in str(messages)
        assert "UNRELATED UNRELATED" not in str(messages)
        if len(model_calls) == 1:
            return _call("browser_open", 1, url=_SEARCH)
        if len(model_calls) == 2:
            raise ValueError("AI provider returned HTTP 400 during agent step (request (4199 tokens) exceeds the available context size (4096 tokens)).")
        if len(model_calls) == 3:
            assert _STORE in str(messages[-1]["content"])
            return _call("browser_open", 2, url=_STORE)
        assert "This shop sells used vinyl" in messages[-1]["content"]
        assert messages[-1]["tool_call_id"] == messages[-2]["tool_calls"][0]["id"]
        return {"text": "I read the shop's page. It sells used vinyl."}

    bridge = {
        "is_enabled": lambda: True, "is_local_only": lambda: False,
        "status": lambda: {"running": False}, "navigate": navigate,
    }
    result = _request(_client(tmp_path, monkeypatch, tools, bridge))
    assert "event: done" in result and "It sells used vinyl" in result
    assert "event: error" not in result and "4199 tokens" not in result
    assert visits == [_SEARCH, _STORE] and len(model_calls) == 4


@pytest.mark.parametrize("tool_kind", ["browser_open", "browser_read", "browser_act"])
def test_browser_verification_stops_before_another_tool_or_model_call(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, tool_kind: str,
) -> None:
    visits: list[str] = []
    model_calls = 0

    def navigate(url: str) -> dict[str, object]:
        visits.append(url)
        return {"url": _CHALLENGE, "title": "Verification", "text": "I'm not a robot"}

    async def tools(*_args: object, **_kw: object) -> dict[str, object]:
        nonlocal model_calls
        model_calls += 1
        assert model_calls == 1
        first_call = {"id": "one", "name": tool_kind, "arguments": {"url": _SEARCH} if tool_kind == "browser_open" else ({"action": "scroll"} if tool_kind == "browser_act" else {})}
        return {"tool_calls": [first_call, {"id": "two", "name": "browser_open", "arguments": {"url": _STORE}}]}

    bridge = {
        "is_enabled": lambda: True, "is_local_only": lambda: False,
        "status": lambda: {"running": tool_kind != "browser_open", "url": _CHALLENGE if tool_kind != "browser_open" else ""},
        "navigate": navigate, "read": lambda: {"url": _CHALLENGE, "title": "Verification", "text": "I'm not a robot"},
        "act": lambda *_a: visits.append("act-should-not-run") or {},
    }
    text = _request(_client(tmp_path, monkeypatch, tools, bridge))
    assert "Complete the check in the open browser" in text and "event: done" in text
    assert model_calls == 1
    assert visits == ([_SEARCH] if tool_kind == "browser_open" else [])


def test_copilot_followup_search_with_open_browser_pane_uses_browser_tools(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    visits: list[str] = []
    seen_sys: list[str] = []

    def navigate(url: str) -> dict[str, object]:
        visits.append(url)
        if "duckduckgo" in url:
            return {"url": url, "title": "DDG", "text": "Niflheim Records", "targets": [{"index": 1, "label": "Niflheim Records", "href": "//duckduckgo.com/l/?uddg=https%3A%2F%2Fniflheimrecords.com%2F&rut=1"}]}
        return {"url": url, "title": "Niflheim Records", "text": "Independent underground music label.", "targets": []}

    async def tools(messages: list[dict[str, Any]], _tools: list[dict[str, Any]], _cfg: object, **_kw: Any) -> dict[str, object]:
        seen_sys.append(str(messages[0]["content"]))
        if len(seen_sys) == 1:
            return _call("browser_open", 1, url="https://html.duckduckgo.com/html/?q=niflheim+records")
        if len(seen_sys) == 2:
            assert "href=https://niflheimrecords.com/" in str(messages[-1]["content"])
            return _call("browser_open", 2, url="https://niflheimrecords.com/")
        return {"text": "Niflheim Records is an independent underground music label."}

    bridge = {"is_enabled": lambda: True, "is_local_only": lambda: False, "status": lambda: {"running": True, "url": "https://www.google.com/", "title": "Google"}, "navigate": navigate}
    res = _client(tmp_path, monkeypatch, tools, bridge).post("/api/copilot/chat/stream", json={
        "model": "deepseek-flash", "provider": "deepseek", "api_key": "k", "agent_id": "saga",
        "context": {"view": "chat", "browser_pane_open": True},
        "messages": [
            {"role": "user", "content": "open google on the broser"},
            {"role": "assistant", "content": "Google is open — tell me what to search for."},
            {"role": "user", "content": "search for niflheim records, open the page and tell me what is tha tpage about"},
        ],
    })
    assert res.status_code == 200 and "independent underground music label" in res.text
    assert "<untrusted_open_tab" in seen_sys[0] and "https://www.google.com/" in seen_sys[0]
    assert visits == ["https://html.duckduckgo.com/html/?q=niflheim+records", "https://niflheimrecords.com/"]
