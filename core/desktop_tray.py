"""Cross-platform Menu Bar / System Tray background mode & non-blocking window close lifecycle."""

from __future__ import annotations

import importlib
import inspect
import json
import sys
import webbrowser
from collections.abc import Callable
from contextlib import suppress
from pathlib import Path
from typing import Any

from core import desktop_autostart
from core.runtime import is_frozen

launch_agent_path = desktop_autostart.launch_agent_path
_FORCE_QUIT = False
_TRAY_INSTALLED = False
_TRAY_REFS: list[object] = []

def is_minimize_to_tray_enabled(data_dir: Path) -> bool:
    """Read minimize_to_tray dynamically from workspace.json without restarting the app."""
    cfg_path = data_dir / "workspace.json"
    if not cfg_path.is_file() or cfg_path.is_symlink():
        return False
    try:
        raw = json.loads(cfg_path.read_text(encoding="utf-8"))
        return isinstance(raw, dict) and raw.get("minimize_to_tray") is True
    except (OSError, ValueError):
        return False

def sync_launch_at_login(enabled: bool, *, data_dir: Path | None = None, exec_cmd: list[str] | None = None, home: Path | None = None) -> dict[str, object]:
    return desktop_autostart.sync_launch_at_login(enabled, is_frozen_app=is_frozen(), data_dir=data_dir, exec_cmd=exec_cmd, home=home)

def _is_macos_app_terminating() -> bool:
    """Return True when macOS App Menu Quit (applicationShouldTerminate_) initiated the close."""
    return sys.platform == "darwin" and any(frame.function == "applicationShouldTerminate_" for frame in inspect.stack()[:10])
def is_tray_supported() -> bool:
    """Return True only on platforms with a native menu-bar/tray restore icon."""
    return sys.platform == "darwin"
def handle_window_closing(win: Any, data_dir: Path, on_quit: Callable[[], None] | None, url: str = "") -> bool | None:
    """Non-blocking close handler (never calls evaluate_js/dialogs on Cocoa main thread)."""
    global _FORCE_QUIT
    terminating = _is_macos_app_terminating()
    if not _FORCE_QUIT and not terminating and is_tray_supported() and is_minimize_to_tray_enabled(data_dir) and hasattr(win, "hide"):
        can_hide = _TRAY_INSTALLED or start_macos_menu_bar(win, on_quit or (lambda: None), url, on_main_thread=True)
        if can_hide:
            with suppress(Exception):
                win.hide()
                return False
    _FORCE_QUIT = False
    # Cocoa still needs to show its unsaved-edits prompt during applicationShouldTerminate_.
    if on_quit is not None and not terminating and not bool(getattr(win, "confirm_close", False)):
        on_quit()
    return None


def build_window_js_api(win_holder: list[Any]) -> object:
    """Expose lock-free desktop bridges for unsaved close prompt and external browser links."""
    def set_unsaved(dirty: bool) -> None:
        if win_holder:
            win_holder[0].confirm_close = bool(dirty)
    def open_external_url(url: str) -> bool:
        clean = str(url or "").strip()
        if not clean.startswith(("http://", "https://")):
            return False
        with suppress(Exception):
            return bool(webbrowser.open(clean, new=2))
        return False
    return type("_RealmDesktopApi", (), {"set_unsaved": staticmethod(set_unsaved), "open_external_url": staticmethod(open_external_url)})()

def bind_window_lifecycle(win: Any, data_dir: Path, on_quit: Callable[[], None] | None, url: str = "") -> None:
    """Attach non-blocking closing/closed callbacks to a pywebview window."""
    if on_quit is None or not hasattr(win, "events"):
        return
    if hasattr(win.events, "closing"):
        win.events.closing += lambda: handle_window_closing(win, data_dir, on_quit, url=url)
    if hasattr(win.events, "closed"):
        win.events.closed += on_quit

def start_macos_menu_bar(win: Any, on_quit: Callable[[], None], url: str, *, on_main_thread: bool = False) -> bool:
    """Attach an idempotent monochrome macOS Menu Bar item safely on the Cocoa main thread."""
    global _TRAY_INSTALLED
    if sys.platform != "darwin":
        return False
    if _TRAY_INSTALLED:
        return True
    try:
        appkit: Any = importlib.import_module("AppKit")
        foundation: Any = importlib.import_module("Foundation")
        app_helper: Any = None if on_main_thread else importlib.import_module("PyObjCTools.AppHelper")
    except ImportError:
        return False

    def _install() -> None:
        global _TRAY_INSTALLED
        if _TRAY_INSTALLED:
            return

        class _RealmTrayDelegate(foundation.NSObject):
            def openApp_(self, _sender: object) -> None:
                with suppress(Exception):
                    win.show()
                    appkit.NSApplication.sharedApplication().activateIgnoringOtherApps_(True)
            def openBrowser_(self, _sender: object) -> None:
                if url:
                    with suppress(Exception):
                        webbrowser.open(url, new=1)
            def quitApp_(self, _sender: object) -> None:
                global _FORCE_QUIT
                if getattr(win, "confirm_close", False):
                    with suppress(Exception):
                        win.show()
                        appkit.NSApplication.sharedApplication().activateIgnoringOtherApps_(True)
                        appkit.NSApplication.sharedApplication().terminate_(None)
                    return
                _FORCE_QUIT = True
                with suppress(Exception):
                    on_quit()
                    win.destroy()
            def appDidBecomeActive_(self, _note: object) -> None:
                with suppress(Exception):
                    win.show()
        delegate = _RealmTrayDelegate.alloc().init()
        with suppress(Exception):
            foundation.NSNotificationCenter.defaultCenter().addObserver_selector_name_object_(delegate, "appDidBecomeActive:", appkit.NSApplicationDidBecomeActiveNotification, None)
        item = appkit.NSStatusBar.systemStatusBar().statusItemWithLength_(appkit.NSVariableStatusItemLength)
        item.button().setTitle_("REALM")
        menu = appkit.NSMenu.alloc().init()
        for label, sel in (("Open REALM Engine", "openApp:"), ("Open in Browser", "openBrowser:"), ("-", ""), ("Quit REALM Engine", "quitApp:")):
            if label == "-":
                menu.addItem_(appkit.NSMenuItem.separatorItem())
                continue
            mi = appkit.NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(label, sel, "")
            mi.setTarget_(delegate)
            menu.addItem_(mi)
        item.setMenu_(menu)
        _TRAY_REFS.extend((delegate, item, menu))
        _TRAY_INSTALLED = True
    try:
        _install() if (on_main_thread or app_helper is None) else app_helper.callAfter(_install)
        return True
    except Exception:
        return False
