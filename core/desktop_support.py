"""Cross-platform desktop diagnostics, native error alerts, shutdown hooks, and browser fallback."""

import logging
import os
import signal
import subprocess
import sys
import threading
import time
import webbrowser
from contextlib import suppress
from pathlib import Path

from core import desktop_win32
from core.desktop_activity import stop_profile
from core.logging_config import configure_logging, log_file_path, make_stdio_log_stream
from core.runtime import data_root, is_frozen

ACTIVE_URL_FILE = ".realm-active-url"
ensure_safe_stdio, has_windows_webview2 = desktop_win32.ensure_safe_stdio, desktop_win32.has_windows_webview2
__all__ = ["ACTIVE_URL_FILE", "clear_active_url", "configure_desktop_logging", "ensure_safe_stdio", "focus_existing_instance", "has_windows_webview2", "record_active_url", "run_browser_fallback", "show_native_error", "trigger_async_cleanup"]


def _is_devnull_stream(stream: object) -> bool:
    if stream is None:
        return True
    try:
        if callable(fileno := getattr(stream, "fileno", None)) and sys.platform != "win32":
            return os.path.samefile(f"/dev/fd/{int(str(fileno()))}", os.devnull)
    except (OSError, ValueError):
        return False
    return False
def configure_desktop_logging(data_dir: Path) -> Path:
    """Configure rotating 0600 logs and route missing/devnull frozen stdio via the single log handler."""
    configure_logging(data_dir)
    target = log_file_path(data_dir)
    if not is_frozen():
        return target
    if _is_devnull_stream(sys.stdout):
        sys.stdout = make_stdio_log_stream(logging.INFO)  # type: ignore[assignment]
    if _is_devnull_stream(sys.stderr):
        sys.stderr = make_stdio_log_stream(logging.ERROR)  # type: ignore[assignment]
    return target
def show_native_error(title: str, message: str) -> None:
    """Display a native OS alert when a windowed desktop build hits a fatal startup error."""
    safe_title, safe_msg = title.replace("\x00", "").strip()[:120] or "REALM Engine", message.replace("\x00", "").strip()[:900]
    try:
        if sys.platform == "darwin":
            cmd = ["osascript", "-e", "on run argv", "-e", 'display dialog (item 2 of argv) with title (item 1 of argv) buttons {"OK"} default button "OK" with icon stop', "-e", "end run", "--", safe_title, safe_msg]
            subprocess.run(cmd, capture_output=True, timeout=30, check=False)
            return
        if sys.platform == "win32":
            import ctypes
            if (user32 := getattr(getattr(ctypes, "windll", None), "user32", None)) is not None:
                user32.MessageBoxW(0, safe_msg, safe_title, 0x10)
                return
        for cmd in (["zenity", "--error", f"--title={safe_title}", f"--text={safe_msg}"], ["kdialog", "--error", safe_msg, "--title", safe_title]):
            try:
                subprocess.run(cmd, capture_output=True, timeout=30, check=False)
                return
            except FileNotFoundError:
                continue
    except (OSError, subprocess.SubprocessError):
        pass
    if sys.stderr is not None:
        with suppress(OSError):
            sys.stderr.write(f"{safe_title}: {safe_msg}\n")
def record_active_url(data_dir: Path, url: str) -> None:
    path = data_dir / ACTIVE_URL_FILE
    if not path.is_symlink():
        with suppress(OSError):
            path.write_text(url.strip() + "\n", encoding="utf-8")
            if os.name != "nt":
                os.chmod(path, 0o600)
def clear_active_url(data_dir: Path, *, non_blocking: bool = False) -> None:
    from core.local_ai_sidecar import shutdown_sidecar
    stop_profile(data_dir)
    with suppress(Exception):
        shutdown_sidecar(non_blocking=non_blocking)
    if not (path := data_dir / ACTIVE_URL_FILE).is_symlink():
        with suppress(OSError):
            path.unlink(missing_ok=True)


def trigger_async_cleanup(data_dir: Path, *, wait_timeout: float = 0.0) -> None:
    """Kick off teardown for sidecar, terminals, browser pilot & worktrees (optionally bounded sync)."""
    clear_active_url(data_dir, non_blocking=(wait_timeout <= 0.0))
    threads: list[threading.Thread] = []
    for mod_name, fn_name, threaded in (
        ("features.terminal.service", "close_all_sessions_async", False),
        ("features.browser_pilot.session", "close_session", True),
        ("features.agent_harness.worktrees", "cleanup_all_worktrees", True),
        ("core.sandbox_driver", "cleanup_active_sandboxes", True),
    ):
        if (mod := sys.modules.get(mod_name)) is not None and callable(fn := getattr(mod, fn_name, None)):
            if threaded:
                th = threading.Thread(target=fn, daemon=True)
                th.start()
                threads.append(th)
            else:
                fn()
    if wait_timeout > 0.0:
        deadline = time.monotonic() + wait_timeout
        for th in threads:
            if (rem := deadline - time.monotonic()) > 0.0:
                th.join(timeout=rem)

def focus_existing_instance(data_dir: Path) -> bool:
    """Bring an already-running desktop app to front or open its active local URL."""
    path = data_dir / ACTIVE_URL_FILE
    url = ""
    if path.is_file() and not path.is_symlink():
        with suppress(OSError):
            cand = path.read_text(encoding="utf-8").strip()
            if cand.startswith(("http://127.0.0.1:", "http://localhost:")):
                url = cand
    if sys.platform == "darwin" and is_frozen():
        with suppress(OSError, subprocess.SubprocessError):
            if subprocess.run(["osascript", "-e", 'tell application "REALM Engine" to activate'], capture_output=True, timeout=3, check=False).returncode == 0:
                return True
    if sys.platform == "win32" and desktop_win32.focus_windows_window():
        return True
    if url:
        with suppress(Exception):
            webbrowser.open(url, new=1)
            return True
    return False
def run_browser_fallback(url: str) -> None:
    """Open local URL in an isolated app-mode browser profile and exit cleanly on close or SIGTERM."""
    import main as launcher
    stop = threading.Event()
    if threading.current_thread() is threading.main_thread() and hasattr(signal, "SIGTERM"):
        with suppress(OSError, ValueError):
            signal.signal(signal.SIGTERM, lambda *_a: stop.set())
    proc: subprocess.Popen[bytes] | None = None
    if browser := launcher.find_app_browser():
        profile = data_root() / ".browser_app_profile"
        if not profile.is_symlink():
            with suppress(OSError):
                profile.mkdir(parents=True, exist_ok=True, mode=0o700)
                proc = subprocess.Popen([browser, f"--user-data-dir={profile.resolve()}", f"--app={url}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if proc is None:
        webbrowser.open(url, new=1)
        if sys.platform == "win32" and is_frozen():
            show_native_error("REALM Engine (Browser Mode)", "WebView2 was unavailable, so REALM Engine opened in your browser.\n\nClick OK when finished to stop the local server.")
            return
    with suppress(KeyboardInterrupt):
        while not stop.is_set() and (proc is None or proc.poll() is None):
            time.sleep(0.5)
