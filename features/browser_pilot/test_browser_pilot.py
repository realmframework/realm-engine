"""Tests for Built-In Browser: Local-Only Lock, SSRF, stdlib CDP WS, REALM Tier 3 & Clip-to-Codex."""

from __future__ import annotations

import base64
import hashlib
import json
import socket
import struct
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

    with pytest.raises(ValueError, match="loopback"):
        cdp_ws.cdp_send_batch("ws://evil.example:9222/devtools/page/1", [("Page.enable", {})])


def test_stdlib_cdp_websocket_handshake_and_json_rpc_roundtrip() -> None:
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.bind(("127.0.0.1", 0))
    port = int(srv.getsockname()[1])
    srv.listen(1)

    def _serve_once() -> None:
        conn, _ = srv.accept()
        with conn:
            req = conn.recv(4096).decode("ascii", errors="replace")
            key_line = next(ln for ln in req.splitlines() if ln.lower().startswith("sec-websocket-key:"))
            key = key_line.split(":", 1)[1].strip()
            acc = base64.b64encode(hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()).decode()
            conn.sendall(f"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: {acc}\r\n\r\n".encode("ascii"))
            # Read masked client frame
            b1, b2 = conn.recv(2)
            ln = b2 & 0x7F
            if ln == 126:
                ln = struct.unpack("!H", conn.recv(2))[0]
            mask = conn.recv(4)
            raw = bytes(b ^ mask[i % 4] for i, b in enumerate(conn.recv(ln)))
            msg = json.loads(raw.decode("utf-8"))
            reply = json.dumps({"id": msg["id"], "result": {"ok": True, "echo": msg["method"]}}).encode("utf-8")
            conn.sendall(bytes([0x81, len(reply)]) + reply)

    t = threading.Thread(target=_serve_once, daemon=True)
    t.start()
    try:
        out = cdp_ws.cdp_send_batch(f"ws://127.0.0.1:{port}/devtools/page/1", [("Page.enable", {})], timeout=5.0)
        assert out == [{"ok": True, "echo": "Page.enable"}]
    finally:
        t.join(timeout=3.0)
        srv.close()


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
