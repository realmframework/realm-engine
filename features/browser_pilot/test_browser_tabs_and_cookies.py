"""Tests for multi-tab Built-In Browser API, persistent cookie store helper, SPA clip & AI cursor."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core import browser_fx, native_browser_store
from features.browser_pilot import router as browser_router
from features.browser_pilot import session


def _client(root: Path, *, local_only: bool = False) -> TestClient:
    app = FastAPI()
    app.include_router(browser_router.build_router(lambda: root, lambda: "knowledge_base", lambda: local_only))
    return TestClient(app)


def test_multi_tab_lifecycle_keeps_existing_tabs_open(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    session.close_session()
    monkeypatch.setattr("features.browser_pilot.service.validate_browser_url", lambda u, resolve_dns=True: u)
    client = _client(tmp_path)

    ov1 = client.get("/api/browser").json()
    assert len(ov1["tabs"]) == 1
    first_id = ov1["active_tab_id"]

    # Clicking '+' opens a second tab without closing the first tab
    ov2 = client.post("/api/browser/tabs", json={}).json()
    assert len(ov2["tabs"]) == 2
    second_id = ov2["active_tab_id"]
    assert second_id != first_id

    # Switch back to tab 1, then close tab 2 -> tab 1 remains intact
    ov3 = client.post(f"/api/browser/tabs/{first_id}/activate").json()
    assert ov3["active_tab_id"] == first_id and len(ov3["tabs"]) == 2

    ov4 = client.delete(f"/api/browser/tabs/{second_id}").json()
    assert len(ov4["tabs"]) == 1 and ov4["active_tab_id"] == first_id


def test_persistent_data_store_uses_deterministic_identifier(tmp_path: Path) -> None:
    captured: list[str] = []

    class _FakeNSUUID:
        def alloc(self) -> _FakeNSUUID:
            return self

        def initWithUUIDString_(self, s: str) -> str:
            return s

    class _FakeStore:
        @staticmethod
        def dataStoreForIdentifier_(uid: str) -> str:
            captured.append(uid)
            return f"store:{uid}"

        @staticmethod
        def defaultDataStore() -> str:
            return "default"

    fake_wk: Any = type("_WK", (), {"WKWebsiteDataStore": _FakeStore})()
    fake_fd: Any = type("_FD", (), {"NSUUID": _FakeNSUUID()})()
    s1 = native_browser_store.persistent_data_store(fake_wk, fake_fd, tmp_path)
    s2 = native_browser_store.persistent_data_store(fake_wk, fake_fd, tmp_path)
    assert s1 == s2 and s1.startswith("store:") and len(captured) == 2 and captured[0] == captured[1]


def test_spa_clip_fallback_and_bold_agent_cursor(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(session, "extract_rendered_dom", lambda: {"url": "https://www.google.com/search?q=paris", "title": "paris - Google", "raw_html": "<html><body><form>Only form</form></body></html>"})
    monkeypatch.setattr(session, "extract_interactive_elements", lambda: {"url": "https://www.google.com/search?q=paris", "title": "paris - Google", "text": "Paris is the capital of France.", "targets": []})
    res = _client(tmp_path).post("/api/browser/clip", json={})
    assert res.status_code == 200 and res.json()["path"].startswith("clips/")
    saved = (tmp_path / "knowledge_base" / res.json()["path"]).read_text(encoding="utf-8")
    assert "Paris is the capital of France." in saved

    js = browser_fx.build_agent_overlay_js("click", 240, 180, "Clicking Search")
    assert "__ra_trail" in js and "__ra_pulse" in js and 'width="36"' in js


def test_native_browser_never_calls_webkit_datastore_off_main_thread(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """attach_native_browser runs on pywebview's background thread and must defer WKWebsiteDataStore to main thread."""
    import sys

    from core import native_browser, native_browser_macos

    called_eagerly = False

    def _boom(*_a: object, **_kw: object) -> object:
        nonlocal called_eagerly
        called_eagerly = True
        raise AssertionError("WKWebsiteDataStore must not be touched off the Cocoa main thread!")

    class _FakeNSObject:
        @classmethod
        def alloc(cls) -> _FakeNSObject:
            return cls()

        def init(self) -> _FakeNSObject:
            return self

    fake_mods: dict[str, Any] = {
        "AppKit": type("_AK", (), {})(),
        "Foundation": type("_FD", (), {"NSObject": _FakeNSObject})(),
        "WebKit": type("_WK", (), {})(),
        "PyObjCTools.AppHelper": type("_AH", (), {"callAfter": staticmethod(lambda fn: None)})(),
    }
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(native_browser_macos.importlib, "import_module", lambda name: fake_mods[name])
    monkeypatch.setattr(native_browser_macos, "persistent_data_store", _boom)
    try:
        assert native_browser_macos.attach_native_browser(object(), tmp_path) is True
        assert called_eagerly is False
    finally:
        native_browser.register_provider(None)


def test_native_meta_sync_js_pushes_full_tab_list_for_popup_new_tabs() -> None:
    st: dict[str, Any] = {
        "w": 800.0,
        "h": 760.0,
        "tabs": [
            {"id": "bt_1", "url": "https://example.com", "title": "Example", "running": True, "private": False},
            {"id": "bt_2", "url": "https://realmframework.org", "title": "REALM", "running": True, "private": True},
        ],
    }
    js = native_browser_store.build_meta_sync_js(st, st["tabs"][1], st["tabs"][1])
    assert "window.realmNativeBrowserMeta" in js
    assert '"bt_1"' in js and '"bt_2"' in js and '"https://realmframework.org"' in js and "true" in js
