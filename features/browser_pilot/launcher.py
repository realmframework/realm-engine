"""Start the bundled, private Browser Pilot renderer and verify its relay."""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
from collections.abc import Callable
from contextlib import ExitStack, suppress
from pathlib import Path

from core.native_browser_store import is_local_only
from core.subprocess_utils import hidden_popen_kwargs
from features.browser_pilot import browser_proxy, cdp_channel, cdp_private, cdp_ws

VIEWPORT_W, VIEWPORT_H = 1280, 800
_PROXIES: dict[int, Callable[[], None]] = {}


def browser_runtime_path() -> Path:
    if getattr(sys, "frozen", False):
        application = Path(sys.executable).parent
        root = application.parent / "Helpers" if sys.platform == "darwin" else application / "browser-runtime"
    else:
        root = Path(__file__).resolve().parents[2] / "build/browser-runtime"
    name = {"darwin": "Electron.app/Contents/MacOS/Electron", "win32": "electron.exe"}.get(sys.platform, "electron")
    return root / name


def detect_browser_binary() -> tuple[str, str] | None:
    executable = browser_runtime_path()
    return ("REALM Browser", str(executable)) if executable.is_file() and not executable.is_symlink() else None


def launch_isolated_browser(root: Path) -> tuple[subprocess.Popen[bytes], str, str, str, browser_proxy.Proxy]:
    """Launch Chromium and verify the shared browsing context before handing out a tab."""
    detected = detect_browser_binary()
    if detected is None:
        raise RuntimeError("The Browser Pilot companion is missing. Reinstall the complete desktop package or stage the runtime for a source checkout.")
    name, exe = detected
    if root.is_symlink():
        raise ValueError("Data directory cannot be a symbolic link.")
    profile_dir = root / ".browser_profile"
    if profile_dir.is_symlink():
        raise ValueError("Browser profile directory cannot be a symbolic link.")
    profile_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    with ExitStack() as cleanup:
        relay = browser_proxy.start_proxy(lambda: is_local_only(root))
        proxy, close_proxy, verify_proxy = relay
        cleanup.callback(close_proxy)
        denied, close_denied, _ = browser_proxy.start_proxy(lambda: True)
        cleanup.callback(close_denied)
        args = [
            exe, f"--realm-browser-profile={profile_dir.resolve()}", f"--proxy-server={denied}",
            "--proxy-bypass-list=<-loopback>", "--disable-quic", "--disable-background-networking",
            "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
            "--force-webrtc-ip-handling-policy=disable_non_proxied_udp",
        ]
        proc, reader, writer = cdp_channel.start_process(args)
        _PROXIES[proc.pid] = cleanup.pop_all().close
    try:
        control = cdp_ws.register(proc.pid, reader, writer)
        manifest = json.loads(Path(__file__).with_name("runtime_manifest.json").read_text(encoding="utf-8"))
        product = cdp_ws.cdp_send_batch(control, [("Browser.getVersion", {})], timeout=25.0)[0].get("product")
        if product != f"REALM Electron/{manifest['version']}":
            raise RuntimeError("The Browser Pilot companion is not the version built for this app.")
        ws_url, _, context = cdp_private.create_protected_cdp_target(proc.pid, cdp_ws, proxy=proxy, verify_proxy=verify_proxy)
        if not ws_url:
            raise RuntimeError("Could not verify REALM's required network proxy.")
        return proc, name, ws_url, context, relay
    except Exception:
        terminate_browser(proc)
        raise


def terminate_browser(proc: subprocess.Popen[bytes] | None) -> None:
    if proc is None:
        return
    cdp_ws.unregister(proc.pid)
    try:
        if sys.platform == "win32":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True, timeout=3, check=False, **hidden_popen_kwargs())
        else:
            with suppress(OSError):
                os.killpg(proc.pid, signal.SIGTERM)
            if proc.poll() is None:
                proc.terminate()
        if proc.poll() is None:
            proc.wait(timeout=3.0)
    except Exception:
        with suppress(Exception):
            if sys.platform != "win32":
                os.killpg(proc.pid, signal.SIGKILL)
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=1.0)
    finally:
        if close_proxy := _PROXIES.pop(proc.pid, None):
            close_proxy()
