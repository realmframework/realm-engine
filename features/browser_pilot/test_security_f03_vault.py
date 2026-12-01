"""Adversarial & regression tests for F-03 (Vault autofill exact-origin enforcement on macOS WKWebView & Chromium CDP)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core import native_browser, vault_store
from features.browser_pilot import session as bp_session
from features.browser_pilot import vault_routes


def _setup_app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    app = FastAPI()
    app.include_router(vault_routes.build_router(), prefix="/api/browser")
    return TestClient(app)


def test_f03_origin_normalization_rejects_malformed_and_userinfo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    client = _setup_app(tmp_path, monkeypatch)
    for bad in ("https://user:pass@example.com", "https://example.com@evil.test", "javascript:alert(1)", "file:///etc/passwd", "http://0.0.0.0:3000", "https://example.com:99999"):
        r = client.post("/api/browser/vault", json={"label": "Bad", "origin": bad, "username": "u", "password": "p"})
        assert r.status_code == 400, f"Malformed origin accepted: {bad}"

    assert vault_store.matches_url("https://example.com", "https://example.com/login") is True
    assert vault_store.matches_url("https://example.com", "https://example.com:443/login") is True
    assert vault_store.matches_url("http://127.0.0.1:3000", "http://127.0.0.1:3000/app") is True
    for bad_live in (
        "https://attacker.example.com/login", "https://other.example/login",
        "http://example.com/login", "https://example.com:8443/login", "about:blank", "",
    ):
        assert vault_store.matches_url("https://example.com", bad_live) is False


def test_f03_native_macos_wkwebview_enforces_origin_and_handles_race(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    client = _setup_app(tmp_path, monkeypatch)
    secret_pw = "SuperSecret-F03-Test-999!"
    added = client.post("/api/browser/vault", json={"label": "Prod Login", "origin": "https://example.com", "username": "alice", "password": secret_pw})
    assert added.status_code == 200
    eid = added.json()["entry"]["id"]

    state: dict[str, Any] = {"url": "https://example.com/login", "eval_result": "filled", "eval_calls": []}

    def _eval(script: str) -> Any:
        state["eval_calls"].append(script)
        return state["eval_result"]

    native_browser.register_provider({"is_running": lambda: True, "refresh_meta": lambda: (state["url"], "Page"), "eval_js": _eval, "run_js": _eval})
    try:
        ok = client.post(f"/api/browser/vault/{eid}/autofill")
        assert ok.status_code == 200 and ok.json()["filled"] is True
        assert len(state["eval_calls"]) == 1 and "origin_mismatch" in state["eval_calls"][0]

        for bad_url in (
            "https://other.example/login", "https://attacker.example.com/login",
            "http://example.com/login", "https://example.com:8443/login",
            "about:blank", "https://example.com@evil.test/login",
        ):
            state["url"] = bad_url
            before = len(state["eval_calls"])
            res = client.post(f"/api/browser/vault/{eid}/autofill")
            assert res.status_code == 403, f"Expected 403 for {bad_url}"
            assert len(state["eval_calls"]) == before and secret_pw not in res.text

        state["url"], state["eval_result"] = "https://example.com/login", "origin_mismatch"
        race = client.post(f"/api/browser/vault/{eid}/autofill")
        assert race.status_code == 409 and secret_pw not in race.text

        audit_text = (tmp_path / "logs" / "audit.jsonl").read_text(encoding="utf-8")
        assert "vault_autofill" in audit_text and "vault_autofill_blocked" in audit_text and secret_pw not in audit_text
    finally:
        native_browser.register_provider(None)


def test_f03_chromium_cdp_path_enforces_origin_and_loopback_dev(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    client = _setup_app(tmp_path, monkeypatch)
    native_browser.register_provider(None)
    added = client.post("/api/browser/vault", json={"label": "Local App", "origin": "http://127.0.0.1:3000", "username": "dev", "password": "dev-pw-not-logged"})
    assert added.status_code == 200
    eid = added.json()["entry"]["id"]

    cdp_methods: list[str] = []
    live: dict[str, str] = {"url": "http://127.0.0.1:3000/login", "eval_val": "filled"}

    def _fake_cdp_batch(_ws: str, cmds: list[tuple[str, dict[str, Any]]]) -> list[dict[str, Any]]:
        method, params = cmds[0]
        cdp_methods.append(method)
        assert method != "Runtime.evaluate", "Metadata and autofill must never trust main-world Runtime.evaluate"
        if method == "Realm.getPageMeta":
            return [{"url": live["url"], "title": "Dev", "origin": "http://127.0.0.1:3000"}]
        if method == "Realm.autofillOrigin":
            assert params.get("expectedOrigin") == "http://127.0.0.1:3000"
            return [{"status": live["eval_val"], "url": live["url"]}]
        return [{}]

    monkeypatch.setattr(bp_session, "is_alive", lambda: True)
    tab = bp_session.tabs_cdp.active_tab(bp_session._SESSION)
    monkeypatch.setitem(tab, "ws_url", "ws://127.0.0.1:9222/page/1")
    monkeypatch.setitem(tab, "running", True)
    monkeypatch.setitem(bp_session._SESSION, "ws_url", "ws://127.0.0.1:9222/page/1")
    monkeypatch.setattr(bp_session.cdp_ws, "cdp_send_batch", _fake_cdp_batch)

    r_ok = client.post(f"/api/browser/vault/{eid}/autofill")
    assert r_ok.status_code == 200 and r_ok.json()["origin"] == "http://127.0.0.1:3000"
    assert cdp_methods == ["Realm.getPageMeta", "Realm.autofillOrigin"]

    live["url"] = "http://127.0.0.1:4000/login"
    before = len(cdp_methods)
    r_bad = client.post(f"/api/browser/vault/{eid}/autofill")
    assert r_bad.status_code == 403 and len(cdp_methods) == before + 1 and "dev-pw-not-logged" not in r_bad.text
