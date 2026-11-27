"""Cover vault summaries and browser failures through the main chat stream."""

from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core.contracts import KnowledgeChunk, SearchResult, TutorConfig, WorkspaceConfig
from features.ui import stream_routes, workspace


@pytest.mark.parametrize(
    ("prompt", "model", "expected_event", "expected_detail", "calls"),
    [
        ("Summarize AI Engineering Fundamentals", "gpt-6.1-terra", "done", "Grounded vault summary", ["tutor"]),
        ("Summarize this page", "gpt-6.2-sol", "error", "connection to the AI provider was interrupted", ["status", "status", "tools"]),
        ("Use the browser to summarize the current page", "gpt-4.1", "error", "connection to the AI provider was interrupted", ["status", "tools"]),
    ],
)
def test_open_tab_does_not_capture_vault_summary_and_browser_failures_stream(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, prompt: str, model: str,
    expected_event: str, expected_detail: str, calls: list[str],
) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(workspace, "REPO_ROOT", tmp_path)
    (tmp_path / "kb").mkdir()
    cfg = WorkspaceConfig(knowledge_dir="kb", active_dirs=["kb"], strict_local_only=False)
    visited: list[str] = []
    chunk = KnowledgeChunk(id="c1", title="AI Engineering Fundamentals", content="Curated evaluation data.", file_path="guide.md", tags=[])
    results = [SearchResult(chunk=chunk, score=1)]

    def route(query: str, **_kwargs: object) -> dict[str, object]:
        return {"label": "Lexical", "routed_query": query, "top_k": 5, "retrieval_mode": "lexical", "rrf_k": 60}

    def status() -> dict[str, object]:
        visited.append("status")
        return {"running": True, "url": "https://example.com/", "title": "An unrelated open tab"}

    async def tutor(query: str, sources: list[SearchResult], config: TutorConfig, **_kwargs: object) -> AsyncIterator[str]:
        visited.append("tutor")
        assert query == prompt and sources == results and config.model == model
        yield "Grounded vault summary"

    async def tools(*_args: Any, **_kwargs: Any) -> dict[str, Any]:
        visited.append("tools")
        raise httpx.ReadError("Synthetic provider disconnect")

    app = FastAPI()
    app.include_router(stream_routes.build_router(
        lambda: cfg, lambda: [chunk], route, lambda *_a, **_kw: results, lambda *_a, **_kw: [],
        tutor, call_tools=tools,
        browser_bridge={"is_enabled": lambda: True, "is_local_only": lambda: False, "status": status},
    ))
    response = TestClient(app).post("/api/chats/c1/turn/stream", headers={"x-knowledge-area": "kb"},
                                    json={"query": prompt, "provider": "openai", "model": model})
    assert response.status_code == 200
    assert f"event: {expected_event}" in response.text and expected_detail in response.text
    assert visited == calls
    if expected_event == "error":
        assert "event: done" not in response.text
