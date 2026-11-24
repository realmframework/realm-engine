"""Tests for Autonomous Web Pilot (Pre-Flight Plan, Tier 1/3 Step-In Pause, SSRF & Local Lock)."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core.contracts import WorkspaceConfig
from features.browser_pilot import router as bp_router
from features.browser_pilot import service as bp_service
from features.browser_pilot import session as bp_session


def _client(tmp_path: Path, *, local_only: bool = False, ai_json: str = "") -> TestClient:
    async def _fake_stream(_msgs: list[dict[str, str]], _cfg: object, max_tokens: int = 400) -> AsyncIterator[dict[str, object]]:
        _ = max_tokens
        yield {"type": "token", "delta": ai_json or '{"action":"done","summary":"Checked pricing tiers."}'}

    app = FastAPI()
    cfg = WorkspaceConfig(knowledge_dir="kb", strict_local_only=local_only)
    app.include_router(bp_router.build_router(lambda: tmp_path, lambda: "kb", lambda: local_only, lambda: cfg, _fake_stream))
    return TestClient(app)


def test_pilot_plan_and_local_lock_guard(tmp_path: Path) -> None:
    locked = _client(tmp_path, local_only=True)
    plan = locked.post("/api/browser/pilot/plan", json={"goal": "Check pricing", "start_url": "https://example.com"})
    assert plan.status_code == 200 and plan.json()["plan"]["tier_3_paused"] is True and len(plan.json()["plan"]["steps"]) == 4

    blocked = locked.post("/api/browser/pilot/step", json={"goal": "Check pricing", "start_url": "https://example.com"})
    assert blocked.status_code == 403 and "Local-Only Lock" in blocked.json()["detail"]


def test_pilot_step_pauses_on_tier3_click_and_resumes_when_approved(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    clicks: list[tuple[str, int, int]] = []
    monkeypatch.setattr(bp_session, "is_alive", lambda: True)
    monkeypatch.setattr(
        bp_session,
        "extract_interactive_elements",
        lambda: {"url": "https://example.com/pricing", "title": "Pricing", "text": "Starter $0 Pro $20", "targets": [{"index": 1, "tag": "button", "label": "View Enterprise", "x": 320, "y": 240, "href": ""}]},
    )
    monkeypatch.setattr(bp_session, "run_interact", lambda req: clicks.append((req.kind, req.x, req.y)) or {"url": "https://example.com/pricing", "title": "Pricing", "screenshot_b64": ""})
    monkeypatch.setattr(bp_service, "get_overview", lambda *_a, **_kw: {"running": True, "url": "https://example.com/pricing", "title": "Pricing"})

    client = _client(tmp_path, ai_json='{"action":"click","target_index":1,"reason":"Open Enterprise pricing details"}')
    paused = client.post("/api/browser/pilot/step", json={"goal": "Inspect Enterprise plan", "step_index": 1, "max_steps": 5})
    assert paused.status_code == 202
    body = paused.json()
    assert body["needs_approval"] is True and body["step"]["tier"] == "tier_3" and body["step"]["x"] == 320 and clicks == []

    resumed = client.post("/api/browser/pilot/step", json={"goal": "Inspect Enterprise plan", "step_index": 2, "max_steps": 5, "approved_step": body["step"]})
    assert resumed.status_code == 200 and resumed.json()["step"]["status"] == "completed"
    assert clicks == [("click", 320, 240)]


def test_pilot_tier1_scroll_done_and_policy_block(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    scrolls: list[str] = []
    monkeypatch.setattr(bp_session, "is_alive", lambda: True)
    monkeypatch.setattr(bp_session, "extract_interactive_elements", lambda: {"url": "https://example.com", "title": "Home", "text": "Welcome", "targets": []})
    monkeypatch.setattr(bp_session, "run_interact", lambda req: scrolls.append(req.kind) or {"url": "https://example.com", "title": "Home", "screenshot_b64": ""})
    monkeypatch.setattr(bp_service, "get_overview", lambda *_a, **_kw: {"running": True, "url": "https://example.com", "title": "Home"})

    c_scroll = _client(tmp_path, ai_json='{"action":"scroll","reason":"Read below fold"}')
    r1 = c_scroll.post("/api/browser/pilot/step", json={"goal": "Read footer", "step_index": 1, "max_steps": 4})
    assert r1.status_code == 200 and r1.json()["done"] is False and scrolls == ["scroll"]

    c_done = _client(tmp_path, ai_json='{"action":"done","summary":"Footer lists MIT license."}')
    r2 = c_done.post("/api/browser/pilot/step", json={"goal": "Read footer", "step_index": 2, "max_steps": 4})
    assert r2.status_code == 200 and r2.json()["done"] is True and "MIT license" in r2.json()["summary"]

    (tmp_path / "policy.json").write_text(json.dumps({"disabled_modules": ["browser_pilot"]}), encoding="utf-8")
    r3 = c_done.post("/api/browser/pilot/step", json={"goal": "Read footer"})
    assert r3.status_code == 403 and "policy" in r3.json()["detail"].lower()


def test_stream_scroll_deltas_immediate_connected_flush_and_socket_pool_close(monkeypatch: pytest.MonkeyPatch) -> None:
    import asyncio

    from core import browser_contracts as bc
    from features.browser_pilot import cdp_ws, stream

    cmds = stream.build_interact_cmds(bc.BrowserInteractRequest(kind="scroll", x=120, y=240, delta_x=-48, delta_y=160), 800, 600)
    assert cmds == [("Input.dispatchMouseEvent", {"type": "mouseWheel", "x": 120, "y": 240, "deltaX": -48, "deltaY": 160})]

    monkeypatch.setattr(bp_session, "active_stream_target", lambda: ("ws://127.0.0.1:9222/devtools/page/1", 800, 600, 2.0))
    monkeypatch.setattr(cdp_ws, "cdp_screencast_iter", lambda *_a: iter(()))

    class _FakeReq:
        async def is_disconnected(self) -> bool:
            return True

    async def _first_chunk() -> str:
        gen = stream.sse_screencast(_FakeReq())  # type: ignore[arg-type]
        return await anext(gen)

    assert asyncio.run(_first_chunk()) == ": connected\n\n"
    cdp_ws.close_cached_sockets()
    assert cdp_ws._POOL == {}


def test_cdp_send_nowait_pipelines_and_subsequent_batch_drains_acks() -> None:
    import base64
    import hashlib
    import socket
    import struct
    import threading

    from features.browser_pilot import cdp_ws
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.bind(("127.0.0.1", 0))
    port, seen = int(srv.getsockname()[1]), []
    srv.listen(1)

    def _serve() -> None:
        conn, _ = srv.accept()
        with conn:
            req = conn.recv(4096).decode("ascii", errors="replace")
            key = next(ln.split(":", 1)[1].strip() for ln in req.splitlines() if ln.lower().startswith("sec-websocket-key:"))
            acc = base64.b64encode(hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()).decode()
            conn.sendall(f"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: {acc}\r\n\r\n".encode("ascii"))
            for _ in range(3):
                _, b2 = conn.recv(2)
                ln = b2 & 0x7F
                if ln == 126:
                    ln = int(struct.unpack("!H", conn.recv(2))[0])
                mask = conn.recv(4)
                msg = json.loads(bytes(b ^ mask[i % 4] for i, b in enumerate(conn.recv(ln))).decode("utf-8"))
                seen.append(str(msg["method"]))
                rep = json.dumps({"id": msg["id"], "result": {"ok": msg["method"]}}).encode("utf-8")
                conn.sendall(bytes([0x81, len(rep)]) + rep)

    t = threading.Thread(target=_serve, daemon=True)
    t.start()
    try:
        ws = f"ws://127.0.0.1:{port}/devtools/page/1"
        cdp_ws.cdp_send_nowait(ws, "Input.dispatchMouseEvent", {"type": "mouseWheel", "deltaY": 40})
        cdp_ws.cdp_send_nowait(ws, "Input.dispatchMouseEvent", {"type": "mouseWheel", "deltaY": 40})
        out = cdp_ws.cdp_send_batch(ws, [("Page.enable", {})])
        assert out == [{"ok": "Page.enable"}]
        assert seen == ["Input.dispatchMouseEvent", "Input.dispatchMouseEvent", "Page.enable"]
    finally:
        cdp_ws.close_cached_sockets()
        t.join(timeout=3.0)
        srv.close()
