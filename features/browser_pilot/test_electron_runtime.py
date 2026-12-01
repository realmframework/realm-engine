"""Exercise the real companion with synthetic pages and a disposable profile."""

from __future__ import annotations

import os
import queue
import signal
import socket
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from core.browser_contracts import BrowserInteractRequest
from features.browser_pilot import browser_proxy, cdp_ws, launcher, session


def _navigate(url: str, **options: object) -> dict[str, object]:
    address, _, _ = session.active_page_meta()
    return cdp_ws.cdp_send_batch(address, [("Page.navigate", {"url": url, **options})])[0]


def _evaluate(expression: str) -> object:
    address, _, _ = session.active_page_meta()
    response = cdp_ws.cdp_send_batch(address, [("Runtime.evaluate", {"expression": expression, "returnByValue": True})])[0]
    result = response.get("result")
    return result.get("value") if isinstance(result, dict) else None


def _network_child(pid: int) -> int:
    if os.name == "nt":
        query = (
            f"Get-CimInstance Win32_Process -Filter 'ParentProcessId = {pid}' | "
            "Where-Object { $_.CommandLine -like '*--utility-sub-type=network.mojom.NetworkService*' } | "
            "Select-Object -ExpandProperty ProcessId"
        )
        value = subprocess.check_output(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", query], text=True, timeout=10)
        return int(value.strip() or "0")
    entries = subprocess.check_output(["ps", "-axo", "pid=,ppid=,command="], text=True, timeout=5).splitlines()
    for line in entries:
        child, parent, cmd = (line.strip().split(None, 2) + [""])[:3]
        if int(parent) == pid and "--utility-sub-type=network.mojom.NetworkService" in cmd:
            return int(child)
    return 0


def _stream_frame() -> dict[str, object]:
    address, _, _ = session.active_page_meta()
    stop = threading.Event()
    events: queue.Queue[dict[str, object]] = queue.Queue(1)

    def stream() -> None:
        for frame in cdp_ws.cdp_screencast_iter(address, 960, 800, stop):
            if frame["type"] == "frame":
                events.put(frame)
                break

    worker = threading.Thread(target=stream, daemon=True)
    worker.start()
    try:
        return events.get(timeout=6)
    finally:
        stop.set()
        worker.join(timeout=3)


def test_electron_runtime_preserves_browser_pilot_and_exact_relay_after_restart(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    if os.environ.get("REALM_TEST_PACKAGED_BROWSER") == "1":
        dist = Path(__file__).resolve().parents[2] / "dist"
        binary = dist / (
            "REALM Engine.app/Contents/Helpers/Electron.app/Contents/MacOS/Electron" if sys.platform == "darwin"
            else "REALM Engine/browser-runtime/electron.exe" if sys.platform == "win32" else "REALM Engine/browser-runtime/electron"
        )
        assert binary.is_file(), "Build the packaged runtime before requesting this check."
        monkeypatch.setattr(launcher, "browser_runtime_path", lambda: binary)
    if launcher.detect_browser_binary() is None:
        pytest.skip("Stage the maintained Browser Pilot runtime to run this native check.")

    class Fixture(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b"<title>Browser Pilot fixture</title><button onclick=\"this.innerText='Clicked'\">Example action</button>")

        def log_message(self, format: str, *args: object) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Fixture)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    original = browser_proxy.connect_destination

    def destination(host, port, dev, local_only):
        if (host, port, dev) == ("realm-pilot.example", 80, None) and not local_only():
            return socket.create_connection(("127.0.0.1", server.server_port), timeout=2)
        return original(host, port, dev, local_only)

    monkeypatch.setattr(browser_proxy, "connect_destination", destination)
    (tmp_path / "workspace.json").write_text('{"strict_local_only": false}', encoding="utf-8")
    normal = "http://realm-pilot.example/"
    local = f"http://127.0.0.1:{server.server_port}/"
    try:
        assert session.run_navigate(tmp_path, normal)[1] == "Browser Pilot fixture"
        assert _evaluate("[typeof process,typeof require].join(',')") == "undefined,undefined"
        assert _evaluate("document.cookie = 'pilot=normal';document.querySelector('button').innerText") == "Example action"
        assert session.snapshot()["screenshot_b64"]
        assert _stream_frame()["data"]
        session.run_interact(BrowserInteractRequest(kind="click", x=25, y=16, initiator="user"))
        assert _evaluate("document.querySelector('button').innerText") == "Clicked"
        session.new_tab()
        assert session.run_navigate(tmp_path, normal + "shared")[1] == "Browser Pilot fixture"
        assert _evaluate("document.cookie") == "pilot=normal"
        session.new_tab(private=True)
        assert session.run_navigate(tmp_path, normal + "private")[1] == "Browser Pilot fixture"
        assert _evaluate("document.cookie") == ""
        assert _navigate(local).get("errorText")
        session.new_tab()
        assert session.run_navigate(tmp_path, local)[1] == "Browser Pilot fixture"
        assert _navigate(normal).get("errorText")
        pid = int(session._SESSION["browser_pid"])
        child = _network_child(pid)
        assert child, "The test companion's network service is missing."
        os.kill(child, signal.SIGTERM)
        deadline = time.monotonic() + 8
        while _network_child(pid) in {0, child}:
            if time.monotonic() >= deadline:
                pytest.fail("Chromium did not recreate the companion's network process.")
            time.sleep(0.2)
        # Chromium can abort an in-flight navigation while the utility process restarts.
        for attempt in range(6):
            _, title = session.run_navigate(tmp_path, local + f"after-restart-{attempt}")
            if title == "Browser Pilot fixture":
                break
        else:
            pytest.fail("The assigned development relay did not recover after the network process restarted.")
        assert _navigate(normal).get("errorText")
        session.new_tab()
        assert session.run_navigate(tmp_path, normal + "after-restart")[1] == "Browser Pilot fixture"
        assert _navigate(local).get("errorText")
        (tmp_path / "workspace.json").write_text('{"strict_local_only": true}', encoding="utf-8")
        assert _navigate(normal).get("errorText")
    finally:
        session.close_session()
        server.shutdown()
        server.server_close()
