"""Regression tests for symmetric split panes, Copilot aura, Graph labels, sidebar, Profile & Memory, Split Browser & Modules Studios/Labs."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from features.ui import app as ui_app


def _local_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("REALM_MODE", raising=False)
    monkeypatch.setattr(ui_app.workspace, "REPO_ROOT", tmp_path)
    return TestClient(ui_app._build_local_app())


def test_symmetric_split_copilot_aura_and_svg_chevrons(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    html = _local_client(tmp_path, monkeypatch).get("/").text
    for marker in (
        'id="center-primary-close-btn"',
        "closePrimarySplitPane",
        "#center-editor-row.is-split-solo",
        'id="cp-agent-dot"',
        "#inspector-sidebar.has-cp-aura",
        "CHEV_DN_SVG",
    ):
        assert marker in html
    assert 'chat_export: "Export ⌄"' not in html
    assert 'chat_export: "Exportieren ⌄"' not in html
    assert 'chat_export: "Exportar ⌄"' not in html


def test_graph_all_labels_and_constellation_backdrop(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    html = _local_client(tmp_path, monkeypatch).get("/").text
    assert 'labelMode === "all" ? 400' in html
    assert "for (let i = 0; i < 84; i++)" in html
    assert "drawGraphBackdrop" in html


def test_persistent_drawer_and_profile_memory_scalable_picker(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    html = _local_client(tmp_path, monkeypatch).get("/").text
    for marker in (
        "CANVAS_KEEP_DRAWER_IDS",
        "dialog.is-canvas-page.keeps-drawer[open]",
        "_realmClosedCanvasOnRail",
        "Profile &amp; Memory",
        "My Profile",
        "pc-picker-panel",
        "data-pc-search",
        "pc_who_lbl",
    ):
        assert marker in html


def test_split_pane_browser_and_modules_studios_vs_labs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    client = _local_client(tmp_path, monkeypatch)
    html = client.get("/").text
    assert '<section id="browser-modal"' in html
    assert '<dialog id="browser-modal"' not in html
    for marker in (
        'id="bp-home-form"',
        'id="bp-bm-popover"',
        'id="bp-restore-chat-btn"',
        'id="mod-ready-grid"',
        'id="mod-labs-grid"',
        'id="mod-labs-sec"',
    ):
        assert marker in html
    assert 'id="bp-pilot-drawer"' not in html and 'id="bp-pilot-toggle-btn"' not in html

    mods_res = client.get("/api/modules")
    assert mods_res.status_code == 200
    mods = mods_res.json()["modules"]
    studios = {m["id"] for m in mods if m.get("maturity") == "studio"}
    labs = {m["id"] for m in mods if m.get("maturity") == "labs"}
    assert studios == {"work_os", "workflows", "learning_craft", "browser_pilot", "programming", "social_studio"}
    assert len(labs) == 6
    assert "health_vitality" in labs and "finance_studio" in labs
