"""Verify zero-regex unified vault + browser routing and strict Local-Only Lock enforcement."""

from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core.contracts import KnowledgeChunk, SearchResult, TutorConfig, WorkspaceConfig
from features.ui import stream_routes, workspace


def _make_app(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, cfg: WorkspaceConfig,
    tutor: Any, tools: Any, bridge: dict[str, Any],
) -> TestClient:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(workspace, "REPO_ROOT", tmp_path)
    (tmp_path / "kb").mkdir(exist_ok=True)
    chunk = KnowledgeChunk(id="c1", title="AI Engineering Fundamentals", content="Curated evaluation data.", file_path="guide.md", tags=[])
    results = [SearchResult(chunk=chunk, score=1)]
    app = FastAPI()
    app.include_router(stream_routes.build_router(
        lambda: cfg, lambda: [chunk],
        lambda q, **_k: {"label": "Lexical", "routed_query": q, "top_k": 5, "retrieval_mode": "lexical", "rrf_k": 60},
        lambda *_a, **_kw: results, lambda *_a, **_kw: [], tutor, call_tools=tools, browser_bridge=bridge,
    ))
    return TestClient(app)


def test_unified_chat_delivers_vault_context_and_browser_tools_without_regexes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    cfg = WorkspaceConfig(knowledge_dir="kb", active_dirs=["kb"], strict_local_only=False)
    seen_msgs: list[list[dict[str, Any]]] = []
    reads: list[str] = []

    async def _tools(msgs: list[dict[str, Any]], tool_defs: list[dict[str, Any]], _cfg: TutorConfig, **_kw: Any) -> dict[str, Any]:
        seen_msgs.append(msgs)
        assert {t["function"]["name"] for t in tool_defs} == {"browser_open", "browser_read", "browser_act", "browser_clip"}
        if "AI Engineering Fundamentals" in str(msgs[-1]["content"]) and "Summarize this page" not in str(msgs[-1]["content"]):
            assert "<untrusted_document_context>" in str(msgs[-1]["content"])
            assert "Curated evaluation data." in str(msgs[-1]["content"])
            return {"text": "Grounded vault summary", "thinking": "", "tool_calls": [], "usage": {}}
        if not reads:
            return {"text": "", "thinking": "", "tool_calls": [{"id": "r1", "name": "browser_read", "arguments": {}}], "usage": {}}
        return {"text": "Live page summary", "thinking": "", "tool_calls": [], "usage": {}}

    async def _unused_tutor(*_a: object, **_kw: object) -> AsyncIterator[str]:
        raise AssertionError("Unified tool loop should handle browser-capable turns")
        yield ""

    bridge: dict[str, Any] = {
        "is_enabled": lambda: True, "is_local_only": lambda: False,
        "status": lambda: {"running": True, "url": "https://example.com/", "title": "Example"},
        "read": lambda: reads.append("read") or {"url": "https://example.com/", "title": "Example", "text": "Example site body"},
    }
    client = _make_app(tmp_path, monkeypatch, cfg, _unused_tutor, _tools, bridge)

    r1 = client.post("/api/chats/c1/turn/stream", headers={"x-knowledge-area": "kb"}, json={"query": "Summarize AI Engineering Fundamentals", "provider": "openai", "model": "gpt-6.1-terra"})
    assert r1.status_code == 200 and "Grounded vault summary" in r1.text and "event: browser_sync" not in r1.text
    assert reads == []

    r2 = client.post("/api/chats/c2/turn/stream", headers={"x-knowledge-area": "kb"}, json={"query": "Summarize this page", "provider": "openai", "model": "gpt-6.2-sol"})
    assert r2.status_code == 200 and "event: browser_sync" in r2.text and "Live page summary" in r2.text
    assert reads == ["read"]


def test_chat_streams_provider_disconnect_error_and_respects_local_only_lock(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    cfg_open = WorkspaceConfig(knowledge_dir="kb", active_dirs=["kb"], strict_local_only=False)

    async def _failing_tools(*_a: Any, **_kw: Any) -> dict[str, Any]:
        raise httpx.ReadError("Synthetic provider disconnect")

    async def _local_tutor(*_a: object, **_kw: object) -> AsyncIterator[str]:
        yield "Strict local answer"

    bridge_open = {"is_enabled": lambda: True, "is_local_only": lambda: False, "status": lambda: {"running": True, "url": "https://example.com/"}}
    err_res = _make_app(tmp_path, monkeypatch, cfg_open, _local_tutor, _failing_tools, bridge_open).post(
        "/api/chats/c3/turn/stream", headers={"x-knowledge-area": "kb"}, json={"query": "Check page", "provider": "openai", "model": "gpt-4.1"},
    )
    assert err_res.status_code == 200 and "event: error" in err_res.text and "connection to the AI provider was interrupted" in err_res.text
    assert "event: done" not in err_res.text

    cfg_locked = WorkspaceConfig(knowledge_dir="kb", active_dirs=["kb"], strict_local_only=True)
    bridge_locked = {"is_enabled": lambda: True, "is_local_only": lambda: True, "status": lambda: {"running": False}}
    ok_res = _make_app(tmp_path, monkeypatch, cfg_locked, _local_tutor, _failing_tools, bridge_locked).post(
        "/api/chats/c4/turn/stream", headers={"x-knowledge-area": "kb"}, json={"query": "Summarize AI Engineering Fundamentals", "provider": "ollama", "model": "qwen3:8b"},
    )
    assert ok_res.status_code == 200 and "Strict local answer" in ok_res.text and "event: done" in ok_res.text
