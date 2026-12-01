"""Tests for Built-In Browser: Local-Only Lock, SSRF, private CDP pipe, REALM Tier 3 & Clip-to-Codex."""

from __future__ import annotations

import json
import os
import threading
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core.json_store import area_store_path
from features.browser_pilot import cdp_ws, session
from features.browser_pilot import router as browser_router


def _client(root: Path, *, area: str = "knowledge_base", local_only: bool = False) -> TestClient:
    app = FastAPI()
    app.include_router(browser_router.build_router(lambda: root, lambda: area, lambda: local_only))
    return TestClient(app)


def test_local_only_lock_and_ssrf_scheme_guards(tmp_path: Path) -> None:
    locked = _client(tmp_path, local_only=True)
    assert locked.get("/api/browser").json()["strict_local_only"] is True
    assert locked.post("/api/browser/navigate", json={"url": "https://example.com"}).status_code == 403
    assert locked.post("/api/browser/interact", json={"kind": "scroll", "delta_y": 200}).status_code == 403
    assert locked.post("/api/browser/nav/reload").status_code == 403

    unlocked = _client(tmp_path, local_only=False)
    for bad in ("file:///etc/passwd", "chrome://settings", "javascript:alert(1)", "http://127.0.0.1:8000/", "http://169.254.169.254/latest/meta-data/"):
        assert unlocked.post("/api/browser/navigate", json={"url": bad}).status_code == 400, f"SSRF allowed: {bad}"

    with pytest.raises(ValueError, match="private process pipe"):
        cdp_ws.cdp_send_batch("ws://evil.example:9222/devtools/page/1", [("Page.enable", {})])


def test_cdp_private_pipe_roundtrip_and_nowait() -> None:
    control_in, browser_out = os.pipe()
    browser_in, control_out = os.pipe()
    seen: list[str] = []

    def serve() -> None:
        with os.fdopen(browser_in, "rb") as reader, os.fdopen(browser_out, "wb") as writer:
            frame = bytearray()
            while byte := reader.read(1):
                if byte != b"\0":
                    frame.extend(byte)
                    continue
                message = json.loads(frame)
                frame.clear()
                method = message["method"]
                seen.append(method)
                if method == "Target.attachToTarget":
                    result = {"sessionId": "test-page"}
                else:
                    assert message["sessionId"] == "test-page"
                    result = {"echo": method}
                writer.write(json.dumps({"id": message["id"], "result": result}).encode() + b"\0")
                writer.flush()

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    pid = 9182
    cdp_ws.register(pid, os.fdopen(control_in, "rb", buffering=0), os.fdopen(control_out, "wb", buffering=0))
    try:
        page = cdp_ws.page_channel(pid, "test-target")
        cdp_ws.cdp_send_nowait(page, "Input.dispatchMouseEvent", {"type": "mouseWheel", "deltaY": 40})
        out = cdp_ws.cdp_send_batch(page, [("Page.enable", {})], timeout=3.0)
        assert out == [{"echo": "Page.enable"}]
        assert seen == ["Target.attachToTarget", "Input.dispatchMouseEvent", "Page.enable"]
    finally:
        cdp_ws.unregister(pid)
        thread.join(timeout=3.0)
    assert not cdp_ws.browser_channel(pid)


def test_navigate_realm_tier3_interact_clip_dom_bookmarks_and_symlink_guard(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Mock session calls so pytest stays 100% offline & deterministic
    state = {"running": False, "url": "", "title": "", "html": "<html><head><title>REALM Guide</title></head><body><h1>REALM Framework v2.0</h1><p>The Codex is truth and Player decisions are recorded clearly.</p></body></html>"}

    def _fake_nav(_root: Path, url: str) -> tuple[str, str]:
        state["running"], state["url"], state["title"] = True, url, "REALM Guide"
        return url, "REALM Guide"

    monkeypatch.setattr("features.browser_pilot.service.validate_browser_url", lambda u, resolve_dns=True: u if u.startswith("http") else f"https://{u}")
    monkeypatch.setattr(session, "run_navigate", _fake_nav)
    monkeypatch.setattr(session, "run_interact", lambda _req: None)
    monkeypatch.setattr(session, "run_nav_step", lambda _act: None)
    monkeypatch.setattr(session, "snapshot", lambda: {"running": state["running"], "browser_name": "Chrome", "url": state["url"], "title": state["title"], "screenshot_b64": "ZmFrZQ==" if state["running"] else ""})
    monkeypatch.setattr(session, "extract_rendered_dom", lambda: {"url": state["url"], "title": state["title"], "raw_html": state["html"]})

    client = _client(tmp_path)
    nav = client.post("/api/browser/navigate", json={"url": "https://realmframework.org"})
    assert nav.status_code == 200 and nav.json()["running"] is True and nav.json()["history"][0]["url"] == "https://realmframework.org"

    # Scroll is Tier 1 -> runs immediately under default tier_1_2
    sc = client.post("/api/browser/interact", json={"kind": "scroll", "delta_y": 300})
    assert sc.status_code == 200 and sc.json()["needs_approval"] is False

    # Click & Type are Tier 3 -> return 202 needs_approval until Player approves!
    clk_gate = client.post("/api/browser/interact", json={"kind": "click", "x": 120, "y": 240, "approved": False})
    assert clk_gate.status_code == 202 and clk_gate.json()["needs_approval"] is True
    clk_ok = client.post("/api/browser/interact", json={"kind": "click", "x": 120, "y": 240, "approved": True})
    assert clk_ok.status_code == 200 and clk_ok.json()["needs_approval"] is False

    # SPA DOM extraction & Clip to Codex
    dom = client.get("/api/browser/dom").json()
    assert "REALM Framework v2.0" in dom["raw_html"]
    clipped = client.post("/api/browser/clip", json={})
    assert clipped.status_code == 200 and clipped.json()["path"].startswith("clips/")
    clip_file = tmp_path / "knowledge_base" / clipped.json()["path"]
    assert clip_file.is_file() and "The Codex is truth" in clip_file.read_text(encoding="utf-8")

    # Bookmarks CRUD
    bm = client.post("/api/browser/bookmarks", json={"title": "REALM", "url": "https://realmframework.org"})
    assert bm.status_code == 200 and len(bm.json()["bookmarks"]) == 1
    bm_id = bm.json()["bookmarks"][0]["id"]
    assert client.delete(f"/api/browser/bookmarks/{bm_id}").status_code == 200
    assert client.delete("/api/browser/bookmarks/bm_missing").status_code == 404

    # Symlink guard
    outside = tmp_path / "outside.json"
    outside.write_text("{}", encoding="utf-8")
    vault = tmp_path / "vault"
    bp = area_store_path("knowledge_base", "browser_pilot.json", vault)
    bp.parent.mkdir(parents=True, exist_ok=True)
    bp.symlink_to(outside)
    assert _client(vault).get("/api/browser").status_code == 400


def test_user_direct_interact_bypasses_agent_tier3_and_resize_updates_viewport(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []
    monkeypatch.setattr(session, "run_interact", lambda req: calls.append(f"{req.initiator}:{req.kind}:{req.capture}"))
    monkeypatch.setattr(session, "run_resize", lambda w, h, dpr=1.0, scheme=None: calls.append(f"resize:{w}x{h}@{dpr}:{scheme}"))
    monkeypatch.setattr(session, "snapshot", lambda: {"running": True, "browser_name": "Chrome", "viewport_w": 580, "viewport_h": 860, "url": "https://example.com", "title": "Example", "screenshot_b64": "AA=="})
    client = _client(tmp_path, local_only=False)
    agent_gate = client.post("/api/browser/interact", json={"kind": "click", "x": 10, "y": 20, "initiator": "agent"})
    assert agent_gate.status_code == 202 and agent_gate.json()["needs_approval"] is True
    user_ok = client.post("/api/browser/interact", json={"kind": "click", "x": 10, "y": 20, "initiator": "user", "capture": False})
    assert user_ok.status_code == 200 and user_ok.json()["needs_approval"] is False and user_ok.json()["overview"] is None
    resized = client.post("/api/browser/resize", json={"viewport_w": 580, "viewport_h": 860, "dpr": 2.0, "color_scheme": "dark"})
    assert resized.status_code == 200 and resized.json()["viewport_w"] == 580 and resized.json()["viewport_h"] == 860
    assert "user:click:False" in calls and "resize:580x860@2.0:dark" in calls
    nb_res = client.post("/api/browser/native-bounds", json={"visible": True, "x": 100.0, "y": 80.0, "width": 600.0, "height": 500.0, "color_scheme": "dark"})
    assert nb_res.status_code == 200 and nb_res.json()["native"] is False
