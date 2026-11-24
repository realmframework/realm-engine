"""Regression tests for native top menu bar, instant folder open + bg hydration, tab drag-reorder & Browser UI."""

from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from core import desktop_menu, linked_vaults
from core.contracts import KnowledgeChunk
from features.ui import app as ui_app
from features.ui import ui_routers


def test_load_area_chunks_returns_immediately_and_hydrates_large_folders_in_background(tmp_path: Path) -> None:
    vault = tmp_path / "big_project"
    vault.mkdir()
    fake_chunks = [
        KnowledgeChunk(id=f"d{i}#0", doc_id=f"d{i}", title=f"Doc {i}", content=f"Body content {i}", file_path=str(vault / f"d{i}.md"), tags=[])
        for i in range(12)
    ]

    done = threading.Event()
    calls: list[bool] = []

    def _fake_hydrate(chunks: list[Any], cached: list[Any], embed_missing: bool = False, **_kw: Any) -> list[Any]:
        calls.append(embed_missing)
        if embed_missing:
            time.sleep(0.05)
            return [c.model_copy(update={"embedding": [0.1, 0.2]}) for c in chunks]
        return chunks

    t0 = time.monotonic()
    out = ui_routers.load_area_chunks(
        vault, tmp_path, auto_embed=True, ingest_dir=lambda _d, **_kw: list(fake_chunks),
        hydrate_embeddings=_fake_hydrate, default_embed_model="nomic-embed-text:v1.5", on_hydrated=done.set,
    )
    assert len(out) == 12
    assert (time.monotonic() - t0) < 0.5
    assert done.wait(timeout=2.0)
    assert calls == [False, True]


def test_desktop_menu_discovers_recent_workspaces_and_dispatches(tmp_path: Path) -> None:
    ext = tmp_path.parent / f"proj_{tmp_path.name}"
    ext.mkdir(exist_ok=True)
    slug, _ = linked_vaults.link_folder(ext, tmp_path, label="My Real Project")
    kb = tmp_path / "knowledge_base"
    kb.mkdir()
    recent = desktop_menu.discover_recent_workspaces(tmp_path)
    assert (slug, "My Real Project") in recent
    assert any(s == "knowledge_base" for s, _ in recent)

    sent: list[str] = []
    fake_win = type("_W", (), {"evaluate_js": lambda _self, js: sent.append(js)})()
    assert desktop_menu.dispatch_menu_action([fake_win], "open-area", slug) is True
    assert sent and "realmDesktopMenu" in sent[0] and slug in sent[0]


def test_ui_includes_open_folder_tab_drag_desktop_menu_and_browser_stream(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("REALM_MODE", raising=False)
    monkeypatch.setattr(ui_app.workspace, "REPO_ROOT", tmp_path)
    client = TestClient(ui_app._build_local_app())
    html = client.get("/").text
    for marker in ('id="add-folder-ws-btn"', "window.realmDesktopMenu", "bindTabStripReorder", 'EventSource("/api/browser/stream")', "/api/browser/resize", "ResizeObserver", "bpFlushWheel", "bpWheelInFlight", "requestAnimationFrame(bpFlushWheel)", "syncAgentBrowserPane", "delta_x", 'decoding="async"', "contain: layout style paint", "preferred_provider", "preferred_model", "preferred_copilot_model"):
        assert marker in html


def test_reorder_macos_main_menu_places_file_first_and_merges_view() -> None:
    class _Menu:
        def __init__(self, title: str, items: list[Any] | None = None) -> None:
            self._t, self._items = title, list(items or [])
        def title(self) -> str:
            return self._t
        def itemArray(self) -> list[Any]:
            return list(self._items)
        def removeItem_(self, it: Any) -> None:
            self._items.remove(it)
        def addItem_(self, it: Any) -> None:
            self._items.append(it)

    class _Item:
        def __init__(self, title: str, sub: _Menu | None = None) -> None:
            self._t, self._sub = title, sub
        def title(self) -> str:
            return self._t
        def submenu(self) -> _Menu | None:
            return self._sub

    fs = _Item("Enter Full Screen")
    default_view = _Item("", _Menu("View", [fs]))
    custom_view = _Item("View", _Menu("View", [_Item("Library"), _Item("Built-In Browser")]))
    main = _Menu("Main", [_Item("REALM Engine", _Menu("REALM Engine")), _Item("", _Menu("Edit")), default_view, _Item("File", _Menu("File")), custom_view, _Item("Go", _Menu("Go")), _Item("Terminal", _Menu("Terminal")), _Item("Help", _Menu("Help"))])
    assert desktop_menu.reorder_macos_main_menu(main) is True
    assert [desktop_menu._menu_title(i) for i in main.itemArray()] == ["REALM Engine", "File", "Edit", "View", "Go", "Terminal", "Help"]
    assert fs in custom_view.submenu().itemArray()  # type: ignore[union-attr]


def test_main_chat_stream_runs_browser_tools_even_when_vault_has_zero_hits(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from fastapi import FastAPI

    from core.contracts import WorkspaceConfig
    from features.ui import stream_routes

    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(ui_app.workspace, "REPO_ROOT", tmp_path)
    (tmp_path / "kb").mkdir()
    cfg = WorkspaceConfig(knowledge_dir="kb", active_dirs=["kb"], strict_local_only=False)
    calls: list[str] = []

    async def _tools(_msgs: list[dict[str, Any]], _t: Any, _c: Any, **_k: Any) -> dict[str, Any]:
        if not calls:
            return {"text": "", "thinking": "", "tool_calls": [{"id": "b1", "name": "browser_open", "arguments": {"url": "https://www.google.com/search?q=capital+of+germany"}}], "usage": {}}
        return {"text": "Searched Google in Built-In Browser: Berlin.", "thinking": "", "tool_calls": [], "usage": {}}

    bridge: dict[str, Any] = {
        "is_enabled": lambda: True, "is_local_only": lambda: False,
        "status": lambda: {"running": True, "url": "https://www.google.com/", "title": "Google"},
        "navigate": lambda u: calls.append(u) or {"url": u, "title": "Google", "text": "Berlin is the capital of Germany.", "targets": []},
        "read": lambda: {"url": "", "title": "", "text": "", "targets": []},
        "act": lambda *_a: {"url": "", "title": "", "text": "", "targets": []},
        "clip": lambda _f: {"path": "clips/x.md", "bytes": 1},
    }
    app = FastAPI()
    app.include_router(stream_routes.build_router(lambda: cfg, lambda: [], lambda q, **_k: {"label": "Auto", "intent": "exact", "routed_query": q, "top_k": 5, "retrieval_mode": "lexical", "rrf_k": 60}, lambda *_a, **_k: [], lambda *_a, **_k: [], lambda *_a, **_k: iter(()), call_tools=_tools, browser_bridge=bridge))  # type: ignore[arg-type]
    raw = TestClient(app).post("/api/chats/c1/turn/stream", json={"query": "use the open browser to search on google the capital of germany", "ask_tutor": True}, headers={"x-knowledge-area": "kb"}).text
    assert calls == ["https://www.google.com/search?q=capital+of+germany"]
    assert "event: browser_sync" in raw and "Berlin" in raw
