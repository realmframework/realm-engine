"""Cross-platform Menu Bar / System Tray background mode & Launch-at-Login helpers (zero extra deps)."""

from __future__ import annotations

import importlib
import json
import os
import plistlib
import subprocess
import sys
import webbrowser
from collections.abc import Callable
from contextlib import suppress
from pathlib import Path
from typing import Any

from core.db import atomic_write_bytes, atomic_write_text
from core.runtime import bundle_root, is_frozen

_MAC_LABEL = "org.realm.engine"
_FORCE_QUIT = False
_TRAY_REFS: list[object] = []


def is_minimize_to_tray_enabled(data_dir: Path) -> bool:
    """Read minimize_to_tray dynamically from workspace.json without restarting the app."""
    cfg_path = data_dir / "workspace.json"
    if not cfg_path.is_file() or cfg_path.is_symlink():
        return False
    try:
        raw = json.loads(cfg_path.read_text(encoding="utf-8"))
        return bool(raw.get("minimize_to_tray", False)) if isinstance(raw, dict) else False
    except (OSError, ValueError):
        return False


def _default_exec_cmd() -> list[str]:
    return [sys.executable] if is_frozen() else [sys.executable, str((bundle_root() / "desktop_app.py").resolve())]
def launch_agent_path(home: Path | None = None) -> Path:
    base = (home or Path.home()).resolve()
    return (base / "Library" / "LaunchAgents" / f"{_MAC_LABEL}.plist") if sys.platform == "darwin" else (base / ".config" / "autostart" / "realm-engine.desktop")
def sync_launch_at_login(enabled: bool, *, data_dir: Path | None = None, exec_cmd: list[str] | None = None, home: Path | None = None) -> dict[str, object]:
    """Enable or disable user-level Launch at Login (macOS LaunchAgent, Windows HKCU Run, Linux autostart)."""
    cmd = list(exec_cmd or _default_exec_cmd())
    if data_dir is not None and not is_frozen():
        cmd += ["--data-dir", str(data_dir.resolve())]
    if sys.platform == "win32":
        try:
            import winreg
            subkey = r"Software\Microsoft\Windows\CurrentVersion\Run"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, subkey, 0, winreg.KEY_SET_VALUE) as key:
                if enabled:
                    winreg.SetValueEx(key, "REALMEngine", 0, winreg.REG_SZ, subprocess.list2cmdline(cmd))
                else:
                    with suppress(FileNotFoundError):
                        winreg.DeleteValue(key, "REALMEngine")
            return {"enabled": enabled, "platform": "win32", "path": f"HKCU\\{subkey}\\REALMEngine", "applied": True}
        except OSError as exc:
            return {"enabled": enabled, "platform": "win32", "applied": False, "error": str(exc)}
    target = launch_agent_path(home)
    if target.is_symlink():
        raise ValueError("Autostart configuration path cannot be a symbolic link.")
    if not enabled:
        target.unlink(missing_ok=True)
        return {"enabled": False, "platform": sys.platform, "path": str(target), "applied": True}
    target.parent.mkdir(parents=True, exist_ok=True)
    if sys.platform == "darwin":
        atomic_write_bytes(target, plistlib.dumps({"Label": _MAC_LABEL, "ProgramArguments": cmd, "RunAtLoad": True, "KeepAlive": False}, fmt=plistlib.FMT_XML))
    else:
        exec_line = " ".join(f'"{a}"' if " " in a else a for a in cmd)
        atomic_write_text(target, f"[Desktop Entry]\nType=Application\nName=REALM Engine\nExec={exec_line}\nX-GNOME-Autostart-enabled=true\n")
    if os.name != "nt":
        with suppress(OSError):
            os.chmod(target, 0o600)
    return {"enabled": True, "platform": sys.platform, "path": str(target), "applied": True}
def handle_window_closing(win: Any, data_dir: Path, on_quit: Callable[[], None] | None) -> bool | None:
    """Non-blocking close handler (never calls evaluate_js/dialogs on Cocoa main thread)."""
    global _FORCE_QUIT
    if not _FORCE_QUIT and is_minimize_to_tray_enabled(data_dir) and hasattr(win, "hide"):
        with suppress(Exception):
            win.hide()
            return False
    _FORCE_QUIT = False
    if on_quit is not None and not bool(getattr(win, "confirm_close", False)):
        on_quit()
    return None
def build_window_js_api(win_holder: list[Any]) -> object:
    """Expose lock-free set_unsaved(dirty) bridge toggling native confirm_close safely."""
    def set_unsaved(dirty: bool) -> None:
        if win_holder:
            win_holder[0].confirm_close = bool(dirty)
    return type("_RealmDesktopApi", (), {"set_unsaved": staticmethod(set_unsaved)})()
def bind_window_lifecycle(win: Any, data_dir: Path, on_quit: Callable[[], None] | None) -> None:
    """Attach non-blocking closing/closed callbacks to a pywebview window."""
    if on_quit is None or not hasattr(win, "events"):
        return
    if hasattr(win.events, "closing"):
        win.events.closing += lambda: handle_window_closing(win, data_dir, on_quit)
    if hasattr(win.events, "closed"):
        win.events.closed += on_quit


def start_macos_menu_bar(win: Any, on_quit: Callable[[], None], url: str) -> bool:
    """Attach a minimal monochrome macOS Menu Bar item via native AppKit (0 extra deps)."""
    if sys.platform != "darwin":
        return False
    try:
        appkit: Any = importlib.import_module("AppKit")
        foundation: Any = importlib.import_module("Foundation")
    except ImportError:
        return False
    try:
        class _RealmTrayDelegate(foundation.NSObject):
            def openApp_(self, _sender: object) -> None:
                with suppress(Exception):
                    win.show()
                    appkit.NSApplication.sharedApplication().activateIgnoringOtherApps_(True)

            def openBrowser_(self, _sender: object) -> None:
                with suppress(Exception):
                    webbrowser.open(url, new=1)

            def quitApp_(self, _sender: object) -> None:
                global _FORCE_QUIT
                _FORCE_QUIT = True
                with suppress(Exception):
                    on_quit()
                    win.destroy()

        delegate = _RealmTrayDelegate.alloc().init()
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
        return True
    except Exception:
        return False
