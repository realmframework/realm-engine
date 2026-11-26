"""Cross-platform isolated Chromium/Chrome/Edge CDP launcher (zero bundle bloat)."""

from __future__ import annotations

import os
import shutil
import signal
import subprocess
import sys
from collections.abc import Callable
from contextlib import suppress
from pathlib import Path

from core.native_browser_store import is_local_only
from core.subprocess_utils import hidden_popen_kwargs
from features.browser_pilot import browser_proxy, cdp_channel, cdp_ws

VIEWPORT_W, VIEWPORT_H = 1280, 800
_PROXIES: dict[int, Callable[[], None]] = {}

_MAC_CANDIDATES: tuple[tuple[str, str], ...] = (
    ("Google Chrome", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
    ("Brave Browser", "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"),
    ("Microsoft Edge", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"),
    ("Chromium", "/Applications/Chromium.app/Contents/MacOS/Chromium"),
)
_WIN_REL_CANDIDATES: tuple[tuple[str, str], ...] = (
    ("Google Chrome", r"Google\Chrome\Application\chrome.exe"),
    ("Microsoft Edge", r"Microsoft\Edge\Application\msedge.exe"),
    ("Brave Browser", r"BraveSoftware\Brave-Browser\Application\brave.exe"),
)
_CLI_CANDIDATES: tuple[tuple[str, str], ...] = (
    ("Google Chrome", "google-chrome"),
    ("Google Chrome", "chrome"),
    ("Chromium", "chromium"),
    ("Chromium", "chromium-browser"),
    ("Brave Browser", "brave-browser"),
    ("Microsoft Edge", "microsoft-edge"),
    ("Microsoft Edge", "msedge"),
)


def detect_browser_binary() -> tuple[str, str] | None:
    """Detect an installed local Chromium-based browser without downloading any runtime."""
    if sys.platform == "darwin":
        home_apps = Path.home() / "Applications"
        for name, path in _MAC_CANDIDATES:
            for cand in (Path(path), home_apps / Path(path).relative_to("/Applications")):
                if cand.is_file():
                    return name, str(cand)
    elif sys.platform == "win32":
        roots = [Path(p) for k in ("LOCALAPPDATA", "PROGRAMFILES", "PROGRAMFILES(X86)") if (p := os.environ.get(k))]
        roots.extend([Path(r"C:\Program Files"), Path(r"C:\Program Files (x86)")])
        for name, rel in _WIN_REL_CANDIDATES:
            for base in roots:
                if (cand := base / rel).is_file():
                    return name, str(cand)
    for name, exe in _CLI_CANDIDATES:
        if found := shutil.which(exe):
            return name, found
    return None


def launch_isolated_browser(root: Path) -> tuple[subprocess.Popen[bytes], int, str, str]:
    """Launch installed Chrome/Edge/Brave in a dedicated isolated profile under data_root."""
    detected = detect_browser_binary()
    if detected is None:
        raise RuntimeError("No local Chrome, Edge, Brave, or Chromium binary detected. Install any Chromium browser to use Built-In Browser.")
    name, exe = detected
    if root.is_symlink():
        raise ValueError("Data directory cannot be a symbolic link.")
    profile_dir = root / ".browser_profile"
    if profile_dir.is_symlink():
        raise ValueError("Browser profile directory cannot be a symbolic link.")
    profile_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    proxy, close_proxy, verify_proxy = browser_proxy.start_proxy(lambda: is_local_only(root))
    args = [
        exe, "--headless=new", "--remote-debugging-pipe",
        f"--user-data-dir={profile_dir}", f"--window-size={VIEWPORT_W},{VIEWPORT_H}",
        "--no-first-run", "--no-default-browser-check", "--disable-extensions", "--disable-sync",
        "--disable-background-networking", "--mute-audio", "--hide-scrollbars",
        f"--proxy-server={proxy}", "--proxy-bypass-list=<-loopback>", "--disable-quic",
        "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
        "--force-webrtc-ip-handling-policy=disable_non_proxied_udp",
    ]
    if sys.platform != "win32":
        args.append("about:blank")
    try:
        proc, reader, writer = cdp_channel.start_process(args)
    except BaseException:
        close_proxy()
        raise
    _PROXIES[proc.pid] = close_proxy
    try:
        control = cdp_ws.register(proc.pid, reader, writer)
        results = cdp_ws.cdp_send_batch(control, [("Target.getTargets", {})], timeout=8.0)
        targets = results[0].get("targetInfos")
        target = next((str(t["targetId"]) for t in targets if isinstance(t, dict) and t.get("type") == "page"), "") if isinstance(targets, list) else ""
        if not target:
            target = str(cdp_ws.cdp_send_batch(control, [("Target.createTarget", {"url": "about:blank"})])[0]["targetId"])
        target = cdp_ws.verify_tab_proxy(proc.pid, target, {"url": "about:blank"}, verify_proxy)
        return proc, proc.pid, cdp_ws.page_channel(proc.pid, target), name
    except Exception:
        terminate_browser(proc)
        raise


def terminate_browser(proc: subprocess.Popen[bytes] | None) -> None:
    if proc is None:
        return
    cdp_ws.unregister(proc.pid)
    try:
        if proc.poll() is None:
            if sys.platform == "win32":
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True, timeout=3, check=False, **hidden_popen_kwargs())
            else:
                with suppress(OSError):
                    os.killpg(proc.pid, signal.SIGTERM)
                proc.terminate()
            proc.wait(timeout=3.0)
    except Exception:
        with suppress(Exception):
            if sys.platform != "win32":
                os.killpg(proc.pid, signal.SIGKILL)
            proc.kill()
    finally:
        if close_proxy := _PROXIES.pop(proc.pid, None):
            close_proxy()
