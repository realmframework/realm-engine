"""Native desktop window launcher for packaged macOS, Windows, and Linux REALM Engine apps."""
import argparse
import importlib
import os
import sys
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any
from urllib.request import Request

import uvicorn

import core.desktop_access as desktop_access
import core.desktop_activity as desktop_activity
from core import companion, desktop_support, desktop_tray, runtime, secrets
from core.desktop_listener import reserve_listener, wait_for_owned_server
from core.desktop_menu import build_app_menus, schedule_macos_menu_order
from core.logging_config import get_logger, log_file_path
from core.subprocess_utils import hydrate_macos_path
from core.version import APP_VERSION

DEFAULT_HOST, DEFAULT_PORT, WINDOW_BG = "127.0.0.1", 8000, "#04060F"
_ACTIVE_CLOSING: Callable[..., None] | None = None
def find_available_port(preferred: int = DEFAULT_PORT, host: str = DEFAULT_HOST) -> int:
    with reserve_listener(preferred, host) as listener:
        return int(listener.getsockname()[1])
def smoke_check(url: str, cookie: str) -> None:
    base = url.rstrip("/")
    for suffix, marker in (("/healthz", b"ok"), ("/", b"<html"), ("/static/ui.css", b"{")):
        with runtime.urlopen_loopback(Request(f"{base}{suffix}", headers={"Cookie": cookie}), timeout=5.0) as response:
            body = response.read(8192)
            if response.status != 200 or marker not in body.lower():
                raise RuntimeError(f"Smoke check failed for {suffix}: status={response.status}")
    if runtime.is_frozen():
        importlib.import_module("webview")
        if sys.platform in {"darwin", "win32"}:
            importlib.import_module("webview.platforms.cocoa" if sys.platform == "darwin" else "webview.platforms.edgechromium")
def open_native_window(url: str, title: str = "REALM Engine") -> None:
    external_url, handoff = desktop_access.prepare_browser_handoff(url)
    stop_observing = None
    try:
        if sys.platform == "win32" and not desktop_support.has_windows_webview2():
            return desktop_support.run_browser_fallback(external_url)
        webview: Any = importlib.import_module("webview")
        webview.settings["ALLOW_DOWNLOADS"], webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = True, True
        storage, win_holder = runtime.data_root() / ".webview", []
        storage.mkdir(parents=True, exist_ok=True)
        win = webview.create_window(title, url, width=1360, height=880, min_size=(960, 640), background_color=WINDOW_BG, text_select=True, zoomable=True, js_api=desktop_tray.build_window_js_api(win_holder))
        win_holder.append(win)
        desktop_tray.bind_window_lifecycle(win, runtime.data_root(), _ACTIVE_CLOSING, url=external_url)
        def _on_gui_ready() -> None:
            schedule_macos_menu_order(win)
            if _ACTIVE_CLOSING is not None and desktop_tray.is_minimize_to_tray_enabled(runtime.data_root()):
                desktop_tray.start_macos_menu_bar(win, _ACTIVE_CLOSING, external_url)
        if handoff is not None:
            stop_observing = desktop_access.observe_macos_quit(handoff.cleanup, (lambda fn=_ACTIVE_CLOSING: fn(True)) if _ACTIVE_CLOSING is not None else None)
        desktop_activity.start_profile(storage.parent, desktop_tray.is_minimize_to_tray_enabled)
        webview.start(_on_gui_ready, private_mode=False, storage_path=str(storage), menu=build_app_menus(win_holder, runtime.data_root()), gui="edgechromium" if sys.platform == "win32" else None)
    except Exception as exc:
        if sys.platform in {"linux", "win32"}:
            get_logger("desktop").warning("Native WebView unavailable (%s); falling back to browser", type(exc).__name__)
            desktop_support.run_browser_fallback(external_url)
            return
        raise
    finally:
        for clean in (stop_observing, handoff.cleanup if handoff is not None else None):
            if clean is not None:
                clean()
def load_asgi_app() -> Any:
    return importlib.import_module("features.ui.app").app
def run_native_desktop(port: int = DEFAULT_PORT, title: str = "REALM Engine", smoke_only: bool = False, window_runner: Callable[[str, str], None] = open_native_window) -> int:
    global _ACTIVE_CLOSING
    asgi_app, listener = load_asgi_app(), reserve_listener(port)
    bound_port = int(listener.getsockname()[1])
    url = f"http://{DEFAULT_HOST}:{bound_port}"
    protected, owner_url, cookie = desktop_access.protect_desktop(asgi_app, bound_port)
    server = uvicorn.Server(uvicorn.Config(protected, host=DEFAULT_HOST, port=bound_port, log_config=None, timeout_graceful_shutdown=3, proxy_headers=False, access_log=False))
    worker = threading.Thread(target=server.run, kwargs={"sockets": [listener.dup()]}, name="realm-desktop-server", daemon=True)
    cmp_pair, started = None, False
    def _on_closing(sync: bool = False) -> None:
        server.should_exit = True
        companion.stop_companion_listener(cmp_pair, join=sync)
        desktop_support.trigger_async_cleanup(runtime.data_root(), wait_timeout=1.8 if sync else 0.0)
        if sync and started:
            worker.join(timeout=1.5)
    _ACTIVE_CLOSING = _on_closing
    try:
        worker.start()
        started = True
        wait_for_owned_server(server, worker)
        if not smoke_only:
            cmp_pair = companion.start_companion_tls_listener(asgi_app, bound_port, find_available_port, enabled=companion.is_companion_enabled(runtime.data_root()))
        desktop_support.record_active_url(runtime.data_root(), url)
        if smoke_only:
            smoke_check(url, cookie)
            if runtime.is_frozen():
                browser = importlib.import_module("features.browser_pilot.launcher")
                process, *_ = browser.launch_isolated_browser(runtime.data_root())
                browser.terminate_browser(process)
        else:
            window_runner(owner_url, title)
    finally:
        _ACTIVE_CLOSING, server.should_exit = None, True
        desktop_support.clear_active_url(runtime.data_root())
        companion.stop_companion_listener(cmp_pair, join=True)
        if started:
            worker.join(timeout=5)
        listener.close()
    return bound_port
def main(argv: list[str] | None = None) -> None:
    desktop_support.ensure_safe_stdio()
    hydrate_macos_path()
    cleaned = [arg for arg in (sys.argv[1:] if argv is None else argv) if not arg.startswith("-psn_")]
    if cleaned and cleaned[0] in {"ask", "mcp"}:
        secrets.load_dotenv_files()
        importlib.import_module("core.cli_commands").dispatch_cli_subcommand(cleaned, runtime.data_root)
        return
    p = argparse.ArgumentParser(description="REALM Engine Desktop App")
    p.add_argument("--version", action="version", version=f"REALM Engine {APP_VERSION}")
    p.add_argument("--port", type=int, default=DEFAULT_PORT)
    p.add_argument("--data-dir", type=Path, help="Override the local vault and settings folder")
    p.add_argument("--title", default="REALM Engine")
    p.add_argument("--smoke-test", action="store_true", help="Verify startup and static assets without opening a window")
    args = p.parse_args(cleaned)
    if not 1 <= args.port <= 65535:
        p.error("Port must be between 1 and 65535")
    os.environ["REALM_MODE"] = "local"
    if args.data_dir:
        os.environ["REALM_DATA_DIR"] = str(args.data_dir.expanduser().resolve())
    secrets.load_dotenv_files()
    directory = runtime.data_root()
    directory.mkdir(parents=True, exist_ok=True)
    desktop_support.configure_desktop_logging(directory)
    try:
        with runtime.instance_lock(directory) as acquired:
            if not acquired:
                if not args.smoke_test:
                    desktop_support.focus_existing_instance(directory)
                print("REALM Engine is already running for this data directory.")
                return
            runtime.seed_starter_vault(directory)
            run_native_desktop(port=args.port, title=args.title, smoke_only=args.smoke_test)
    except Exception as exc:
        get_logger("desktop").exception("Fatal desktop startup error")
        if runtime.is_frozen() and not args.smoke_test:
            desktop_support.show_native_error("REALM Engine could not start", f"{exc}\n\nDiagnostic log:\n{log_file_path(directory)}")
        raise
if __name__ == "__main__":
    main()
