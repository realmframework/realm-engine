"""Verify that a live high-DPI Browser Pilot frame visibly reflects input."""

from __future__ import annotations

import base64
import io
import os
import queue
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from PIL import Image

from core.browser_contracts import BrowserInteractRequest
from features.browser_pilot import cdp_ws, launcher, session

FIXTURE_PAGE = b"""<!doctype html><title>Live viewport fixture</title>
<style>
  body { min-height: 1800px; }
  #marker { position: fixed; top: 0; left: 0; width: 44px; height: 44px; background: red; }
  button { position: absolute; top: 56px; left: 12px; width: 100px; height: 40px; }
</style>
<div id="marker"></div><button>Click</button>
<script>
  const marker = document.getElementById('marker');
  document.querySelector('button').onclick = () => { marker.style.background = 'lime'; };
  addEventListener('scroll', () => { if (scrollY > 100) marker.style.background = 'blue'; });
</script>"""


class _Fixture(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(FIXTURE_PAGE)

    def log_message(self, format: str, *args: object) -> None:
        pass


def _await_color(frames: queue.Queue[dict[str, object]], channel: int) -> None:
    deadline = time.monotonic() + 6
    while (remaining := deadline - time.monotonic()) > 0:
        try:
            frame = frames.get(timeout=remaining)
        except queue.Empty:
            break
        with Image.open(io.BytesIO(base64.b64decode(str(frame["data"])))) as image:
            pixel = image.convert("RGB").getpixel((16, 16))
        assert isinstance(pixel, tuple)
        if pixel[channel] > 200 and all(value < 60 for index, value in enumerate(pixel) if index != channel):
            return
    pytest.fail(f"The live viewport never displayed the expected {('red', 'green', 'blue')[channel]} marker.")


def test_retina_stream_updates_after_click_and_scroll(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    if os.environ.get("REALM_TEST_PACKAGED_BROWSER") == "1":
        dist = Path(__file__).resolve().parents[2] / "dist"
        relative = (
            "REALM Engine.app/Contents/Helpers/Electron.app/Contents/MacOS/Electron"
            if sys.platform == "darwin" else "REALM Engine/browser-runtime/electron.exe"
        )
        binary = dist / relative
        assert binary.is_file(), "Build the packaged runtime before requesting this check."
        monkeypatch.setattr(launcher, "browser_runtime_path", lambda: binary)
    if launcher.detect_browser_binary() is None:
        pytest.skip("Stage the maintained Browser Pilot runtime to run this native check.")

    (tmp_path / "workspace.json").write_text('{"strict_local_only": false}', encoding="utf-8")
    with ThreadingHTTPServer(("127.0.0.1", 0), _Fixture) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        stop = threading.Event()
        worker = None
        try:
            url = f"http://127.0.0.1:{server.server_port}/"
            assert session.run_navigate(tmp_path, url, viewport_w=420, viewport_h=640, dpr=2)[1] == "Live viewport fixture"
            address, _, _ = session.active_page_meta()
            metrics = cdp_ws.cdp_send_batch(address, [("Runtime.evaluate", {
                "expression": "[innerWidth, innerHeight, devicePixelRatio]", "returnByValue": True,
            })])[0]
            result = metrics["result"]
            assert isinstance(result, dict) and result["value"] == [420, 640, 2]
            frames: queue.Queue[dict[str, object]] = queue.Queue(3)

            def read_frames() -> None:
                for frame in cdp_ws.cdp_screencast_iter(address, 1920, 1440, stop):
                    if frame["type"] == "frame":
                        try:
                            frames.put_nowait(frame)
                        except queue.Full:
                            pass

            worker = threading.Thread(target=read_frames, daemon=True)
            worker.start()
            _await_color(frames, 0)
            session.run_interact(BrowserInteractRequest(kind="click", x=50, y=76, initiator="user", capture=False))
            _await_color(frames, 1)
            session.run_interact(BrowserInteractRequest(kind="scroll", x=90, y=180, delta_y=380, initiator="user", capture=False))
            _await_color(frames, 2)
        finally:
            stop.set()
            if worker is not None:
                worker.join(timeout=3)
            session.close_session()
            server.shutdown()
