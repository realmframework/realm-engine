"""Cross-platform isolated Chromium/Chrome/Edge CDP launcher (zero bundle bloat)."""

from __future__ import annotations

import json
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

from core import runtime

VIEWPORT_W, VIEWPORT_H = 1280, 800

_MAC_CANDIDATES: tuple[tuple[str, str], ...] = (
    ("Google Chrome", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
    ("Brave Browser", "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"),
    ("Microsoft Edge", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"),
    ("Chromium", "/Applications/Chromium.app/Contents/MacOS/Chromium"),
)
_WIN_CANDIDATES: tuple[tuple[str, str], ...] = (
    ("Google Chrome", r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    ("Google Chrome (x86)", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    ("Microsoft Edge", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    ("Microsoft Edge", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    ("Brave Browser", r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe"),
)
_LINUX_CANDIDATES: tuple[tuple[str, str], ...] = (
    ("Google Chrome", "google-chrome"),
    ("Chromium", "chromium"),
    ("Chromium", "chromium-browser"),
    ("Brave Browser", "brave-browser"),
    ("Microsoft Edge", "microsoft-edge"),
)


def detect_browser_binary() -> tuple[str, str] | None:
    """Detect an installed local Chromium-based browser without downloading any runtime."""
    if sys.platform == "darwin":
        for name, path in _MAC_CANDIDATES:
            if Path(path).is_file():
                return name, path
    elif sys.platform == "win32":
        for name, path in _WIN_CANDIDATES:
            if Path(path).is_file():
                return name, path
    for name, exe in _LINUX_CANDIDATES:
        if found := shutil.which(exe):
            return name, found
    return None


def _free_loopback_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def fetch_page_ws_url(port: int, timeout: float = 8.0) -> str:
    """Wait for local CDP /json/list and return the primary page webSocketDebuggerUrl."""
    deadline = time.monotonic() + timeout
    url = f"http://127.0.0.1:{port}/json/list"
    while time.monotonic() < deadline:
        try:
            with runtime.urlopen_loopback(url, timeout=1.0) as res:
                targets = json.loads(res.read(256_000).decode("utf-8", errors="replace"))
            if isinstance(targets, list):
                for t in targets:
                    if isinstance(t, dict) and t.get("type") == "page" and isinstance(t.get("webSocketDebuggerUrl"), str):
                        return t["webSocketDebuggerUrl"]
        except Exception:
            time.sleep(0.15)
    raise RuntimeError("Isolated browser started but did not expose a local CDP page target.")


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
    profile_dir.mkdir(parents=True, exist_ok=True)
    port = _free_loopback_port()
    args = [
        exe, "--headless=new", "--remote-debugging-address=127.0.0.1", f"--remote-debugging-port={port}",
        f"--user-data-dir={profile_dir}", f"--window-size={VIEWPORT_W},{VIEWPORT_H}",
        "--no-first-run", "--no-default-browser-check", "--disable-extensions", "--disable-sync",
        "--disable-background-networking", "--mute-audio", "--hide-scrollbars", "about:blank",
    ]
    proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        ws_url = fetch_page_ws_url(port)
    except Exception:
        terminate_browser(proc)
        raise
    return proc, port, ws_url, name


def terminate_browser(proc: subprocess.Popen[bytes] | None) -> None:
    if proc is None:
        return
    try:
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=3.0)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass
