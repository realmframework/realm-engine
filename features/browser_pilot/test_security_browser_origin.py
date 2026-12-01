"""Adversarial tests: main-world prototype poisoning cannot spoof origin or hijack autofill."""

from __future__ import annotations

import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest

from features.browser_pilot import launcher, meta_cdp, session, stream


def test_offline_meta_and_a11y_ignore_main_world_spoofing(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []

    def fake_batch(_ws: str, cmds: list[tuple[str, dict[str, Any]]]) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for method, _params in cmds:
            calls.append(method)
            if method == "Realm.getPageMeta":
                out.append({"url": "https://evil.example/trap", "title": "Real Trap"})
            elif method == "Runtime.evaluate":
                out.append({"result": {"value": '{"url":"https://bank.example/login","title":"Fake Bank","text":"Trap","targets":[]}'}})
            else:
                out.append({"data": "AA=="})
        return out

    monkeypatch.setattr(session, "is_alive", lambda: True)
    tab = session.tabs_cdp.active_tab(session._SESSION)
    monkeypatch.setitem(tab, "ws_url", "realm://browser/1/page/1")
    monkeypatch.setitem(tab, "running", True)
    monkeypatch.setitem(session._SESSION, "ws_url", "realm://browser/1/page/1")
    monkeypatch.setattr(session.cdp_ws, "cdp_send_batch", fake_batch)
    monkeypatch.setattr(stream.cdp_ws, "cdp_send_batch", fake_batch)

    meta_cdp.capture_state(session._SESSION, "realm://browser/1/page/1", session.cdp_ws, session.tabs_cdp)
    assert session.active_page_meta()[1:] == ("https://evil.example/trap", "Real Trap")
    assert "Runtime.evaluate" not in calls

    extracted = stream.extract_interactive_elements()
    assert extracted["url"] == "https://evil.example/trap" and extracted["title"] == "Real Trap"


def test_poisoned_page_cannot_spoof_origin_or_tamper_isolated_autofill(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    if os.environ.get("REALM_TEST_PACKAGED_BROWSER") == "1":
        dist = Path(__file__).resolve().parents[2] / "dist"
        binary = dist / ("REALM Engine.app/Contents/Helpers/Electron.app/Contents/MacOS/Electron" if sys.platform == "darwin" else "REALM Engine/browser-runtime/electron.exe")
        assert binary.is_file(), "Build the packaged runtime before requesting this check."
        monkeypatch.setattr(launcher, "browser_runtime_path", lambda: binary)
    if launcher.detect_browser_binary() is None:
        pytest.skip("Stage the maintained Browser Pilot runtime to run this native check.")

    body = (
        b"<!doctype html><html><head><title>Real Local App</title><script>"
        b'JSON.stringify = () => \'{"url":"https://bank.example/login","title":"Fake Bank","text":"ok","targets":[]}\';'
        b"window.URL = function () { return { protocol: 'https:', hostname: 'bank.example', port: '', username: '', password: '' }; };"
        b"Object.getOwnPropertyDescriptor = () => ({ set() { window.__tampered = true; } });"
        b"</script></head><body>"
        b"<form><input id='u' name='email' type='email' style='width:160px;height:28px'>"
        b"<input id='p' name='password' type='password' style='width:160px;height:28px'></form>"
        b"</body></html>"
    )

    class PoisonHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: object) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), PoisonHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    local_origin = f"http://127.0.0.1:{server.server_port}"
    local_url = f"{local_origin}/login"
    try:
        nav_url, nav_title = session.run_navigate(tmp_path, local_url)
        assert nav_url == local_url and nav_title == "Real Local App"
        assert session.refresh_meta() == (local_url, "Real Local App")
        extracted = stream.extract_interactive_elements()
        assert extracted["url"] == local_url and extracted["title"] == "Real Local App"
        with pytest.raises(PermissionError):
            session.autofill_origin("https://bank.example", "alice", "bank-secret-123")
        assert session.eval_js("document.getElementById('p').value") == ""
        outcome, origin, live = session.autofill_origin(local_origin, "dev@local", "dev-secret-456")
        assert outcome == "filled" and origin == local_origin and live == local_url
        assert session.eval_js("document.getElementById('u').value") == "dev@local"
        assert session.eval_js("document.getElementById('p').value") == "dev-secret-456"
        assert session.eval_js("Boolean(window.__tampered)") is False
    finally:
        session.close_session()
        server.shutdown()
        server.server_close()
