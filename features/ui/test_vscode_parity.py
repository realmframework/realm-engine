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
    for marker in ('id="add-folder-ws-btn"', "window.realmDesktopMenu", "bindTabStripReorder", 'EventSource("/api/browser/stream")', "/api/browser/resize", "ResizeObserver", "bpFlushWheel", "bpWheelInFlight", "delta_x", 'decoding="async"', "contain: layout style paint"):
        assert marker in html
