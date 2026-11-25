"""Tests for Private Browser Tabs, zero-history isolation, loopback dev preview & native ephemeral store."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core import native_browser_store
from features.browser_pilot import router as browser_router
from features.browser_pilot import session as browser_session


def test_private_browser_tab_no_history_loopback_dev_and_native_ephemeral_store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    browser_session.close_session()
    monkeypatch.setattr(browser_session, "run_navigate", lambda _r, u, **_kw: (u, "Local Dev UI"))
    app = FastAPI()
    app.include_router(browser_router.build_router(lambda: tmp_path, lambda: "kb", lambda: True))
    locked = TestClient(app)

    # Local-Only Lock blocks external sites & metadata; allow_loopback=True permits local dev UIs only
    assert locked.post("/api/browser/navigate", json={"url": "https://example.com", "allow_loopback": True}).status_code == 403
    assert locked.post("/api/browser/navigate", json={"url": "http://169.254.169.254/", "allow_loopback": True}).status_code == 403
    assert locked.post("/api/browser/navigate", json={"url": "http://127.0.0.1:3000/", "allow_loopback": False}).status_code == 403

    # Private Tab targeting localhost succeeds under Local-Only Lock and does NOT record history
    pv = locked.post("/api/browser/tabs", json={"url": "localhost:3000/login", "private": True, "allow_loopback": True})
    assert pv.status_code == 200
    body = pv.json()
    assert body["private"] is True and any(t["private"] for t in body["tabs"])
    assert body["history"] == []

    # Normal tab to localhost records history
    pub = locked.post("/api/browser/tabs", json={"url": "http://127.0.0.1:3000/dashboard", "private": False, "allow_loopback": True})
    assert pub.status_code == 200 and pub.json()["private"] is False
    assert pub.json()["history"] and pub.json()["history"][0]["url"] == "http://127.0.0.1:3000/dashboard"

    # Native macOS ephemeral WKWebsiteDataStore & loopback allowlist helper
    fake_wk: Any = type("_WK", (), {"WKWebsiteDataStore": type("_S", (), {"nonPersistentDataStore": staticmethod(lambda: "ephemeral-store")})})()
    assert native_browser_store.ephemeral_data_store(fake_wk) == "ephemeral-store"
    assert native_browser_store.url_allowed("http://localhost:3000/app", tmp_path) is True
    assert native_browser_store.url_allowed("http://169.254.169.254/latest", tmp_path) is False
