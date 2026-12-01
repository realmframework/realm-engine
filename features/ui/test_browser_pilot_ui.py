"""UI integration & public-mode isolation tests for Built-In Browser & Web Pilot."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from features.ui import app as ui_app


def test_public_mode_never_exposes_browser_pilot_endpoints(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("REALM_MODE", "public")
    client = TestClient(ui_app.build_public_app())
    for path in ("/api/browser", "/api/browser/dom"):
        assert client.get(path).status_code == 404, f"Public mode leaked {path}"
    assert client.post("/api/browser/navigate", json={"url": "https://example.com"}).status_code == 404
    assert client.post("/api/browser/interact", json={"kind": "scroll"}).status_code == 404
    assert client.post("/api/browser/clip", json={}).status_code == 404
    assert client.post("/api/browser/bookmarks", json={"title": "X", "url": "https://example.com"}).status_code == 404


def test_local_ui_renders_browser_pilot_and_module_toggle(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("REALM_MODE", raising=False)
    monkeypatch.setattr(ui_app.workspace, "REPO_ROOT", tmp_path)
    client = TestClient(ui_app._build_local_app())

    html = client.get("/").text
    for marker in (
        'id="topbar-browser-btn"',
        'data-mod-gate="browser_pilot"',
        'id="browser-modal"',
        'id="bp-tablist"',
        'id="bp-viewport-img"',
        'id="bp-clip-btn"',
        'id="bp-seo-btn"',
        "openBrowserHub",
        "renderBpTabs",
        "bpRectsOverlap",
        "positionToastSafely",
        "I18N_BROWSER",
    ):
        assert marker in html

    tog = client.patch("/api/modules/browser_pilot", json={"enabled": True})
    assert tog.status_code == 200
    assert any(m["id"] == "browser_pilot" and m["enabled"] for m in tog.json()["modules"])
    ov = client.get("/api/browser")
    assert ov.status_code == 200 and ov.json()["running"] is False
