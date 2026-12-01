"""Native cross-platform desktop top menu bar (File, Edit, View, Go, Terminal, Help + Open Recent)."""

from __future__ import annotations

import importlib
import json
import sys
import threading
import time
from collections.abc import Callable
from contextlib import suppress
from pathlib import Path
from typing import Any

from core.file_types import REALM_RESERVED_ROOT_DIRS
from core.linked_vaults import load_linked_vaults

_MAX_RECENT = 12
_MAC_MENU_ORDER = ("File", "Edit", "View", "Go", "Terminal", "Window", "Help")

def discover_recent_workspaces(data_dir: Path) -> list[tuple[str, str]]:
    """Return ``[(slug, display_label), ...]`` for linked project folders and managed workspaces."""
    items, seen = [], set()
    for slug, info in load_linked_vaults(data_dir).items():
        if slug not in seen:
            seen.add(slug)
            items.append((slug, str(info.get("label") or slug)))
    if data_dir.is_dir():
        with suppress(OSError):
            for child in sorted(data_dir.iterdir(), key=lambda p: p.name.lower()):
                if not child.is_dir() or child.is_symlink() or child.name.startswith(".") or child.name in REALM_RESERVED_ROOT_DIRS or child.name in seen:
                    continue
                if child.name == "knowledge_base" or (child / ".realm_area").is_file() or (child / "index.json").is_file():
                    seen.add(child.name)
                    items.append((child.name, child.name.replace("_", " ").replace("-", " ")))
    return items[:_MAX_RECENT]

def dispatch_menu_action(win_holder: list[Any], action: str, arg: str = "") -> bool:
    """Trigger a frontend menu command safely on the active pywebview window."""
    if not win_holder or not hasattr(win_holder[0], "evaluate_js"):
        return False
    script = f"window.realmDesktopMenu && window.realmDesktopMenu({json.dumps(action)}, {json.dumps(arg)});"
    with suppress(Exception):
        win_holder[0].evaluate_js(script)
        return True
    return False

def _act(win_holder: list[Any], action: str, arg: str = "") -> Callable[[], None]:
    def _run() -> None:
        dispatch_menu_action(win_holder, action, arg)
    return _run

def _menu_title(item: Any) -> str:
    sub = item.submenu() if hasattr(item, "submenu") else None
    t = sub.title() if sub is not None and hasattr(sub, "title") else ""
    return str(t or (item.title() if hasattr(item, "title") else "") or "")

def reorder_macos_main_menu(main_menu: Any | None = None) -> bool:
    """Place File before Edit & View on macOS and merge pywebview's default View (Full Screen) into View."""
    appkit = None
    if main_menu is None:
        if sys.platform != "darwin":
            return False
        try:
            appkit = importlib.import_module("AppKit")
            main_menu = appkit.NSApplication.sharedApplication().mainMenu()
        except Exception:
            return False
    if main_menu is None:
        return False
    items = list(main_menu.itemArray())
    if len(items) < 2:
        return False
    rest = items[1:]
    views = [it for it in rest if _menu_title(it) == "View"]
    if len(views) >= 2:
        default_v, custom_v = views[0], views[-1]
        d_sub, c_sub = default_v.submenu(), custom_v.submenu()
        if d_sub is not None and c_sub is not None and (d_items := list(d_sub.itemArray())):
            if appkit is not None:
                c_sub.addItem_(appkit.NSMenuItem.separatorItem())
            for sub_it in d_items:
                d_sub.removeItem_(sub_it)
                c_sub.addItem_(sub_it)
        rest = [it for it in rest if it is not default_v]
    rank = {name: i for i, name in enumerate(_MAC_MENU_ORDER)}
    ordered = sorted(rest, key=lambda it: rank.get(_menu_title(it), len(_MAC_MENU_ORDER)))
    if len(views) < 2 and [_menu_title(i) for i in rest] == [_menu_title(i) for i in ordered]:
        return True
    for it in items[1:]:
        main_menu.removeItem_(it)
    for it in ordered:
        main_menu.addItem_(it)
    return True

def schedule_macos_menu_order(win: Any) -> None:
    """Reorder macOS NSMenu onto standard Apple HIG / VS Code order once pywebview mounts the window."""
    if sys.platform != "darwin":
        return

    def _run_on_main() -> None:
        with suppress(Exception):
            importlib.import_module("PyObjCTools.AppHelper").callAfter(reorder_macos_main_menu)

    with suppress(Exception):
        win.events.shown += _run_on_main

    def _delayed() -> None:
        for delay in (0.15, 0.6):
            time.sleep(delay)
            _run_on_main()

    threading.Thread(target=_delayed, name="realm-macos-menu", daemon=True).start()

def build_app_menus(win_holder: list[Any], data_dir: Path) -> list[Any]:
    """Build native pywebview Menu hierarchy in standard File | Edit | View | Go | Terminal | Help order."""
    try:
        mod: Any = importlib.import_module("webview.menu")
        menu_cls, act_cls, sep_cls = mod.Menu, mod.MenuAction, mod.MenuSeparator
    except Exception:
        return []
    recent = discover_recent_workspaces(data_dir)
    recent_items: list[Any] = [act_cls(lbl, _act(win_holder, "open-area", slug)) for slug, lbl in recent] if recent else [act_cls("No Recent Workspaces", lambda: None)]
    return [
        menu_cls("__app__", [act_cls("Settings…", _act(win_holder, "settings")), act_cls("Check for Updates…", _act(win_holder, "check-updates"))]),
        menu_cls("File", [
            act_cls("New Chat", _act(win_holder, "new-chat")), act_cls("New Note…", _act(win_holder, "new-note")), sep_cls(),
            act_cls("Open Folder…", _act(win_holder, "open-folder")), act_cls("Add Folder to Workspace…", _act(win_holder, "add-folder")),
            act_cls("New Blank Workspace…", _act(win_holder, "new-workspace")), menu_cls("Open Recent", recent_items), sep_cls(),
            act_cls("Save File", _act(win_holder, "save-file")), act_cls("Close Tab", _act(win_holder, "close-tab")),
            act_cls("Close Workspace", _act(win_holder, "close-workspace")), sep_cls(), act_cls("Settings…", _act(win_holder, "settings")),
        ]),
        menu_cls("View", [
            act_cls("Chat & Home", _act(win_holder, "section", "chat")), act_cls("Files Explorer", _act(win_holder, "section", "files")),
            act_cls("Library", _act(win_holder, "section", "library")), act_cls("2D Knowledge Graph", _act(win_holder, "section", "graph")), sep_cls(),
            act_cls("Split Chat Right", _act(win_holder, "split-chat")), act_cls("Built-In Browser", _act(win_holder, "browser")), sep_cls(),
            act_cls("Toggle Left Sidebar", _act(win_holder, "toggle-left")), act_cls("Toggle Right Sidebar (Copilot)", _act(win_holder, "toggle-right")),
            act_cls("Toggle Bottom Panel", _act(win_holder, "toggle-bottom")), sep_cls(),
            act_cls("Modules Hub", _act(win_holder, "modules")), act_cls("Profile & Memory", _act(win_holder, "memory")),
        ]),
        menu_cls("Go", [
            act_cls("Quick Search & Commands…", _act(win_holder, "quick-search")),
            act_cls("Reveal Active File", _act(win_holder, "reveal-file")),
            act_cls("Agents & Answer Formats", _act(win_holder, "section", "studio")),
        ]),
        menu_cls("Terminal", [act_cls("Toggle Terminal", _act(win_holder, "terminal")), act_cls("New Terminal Tab", _act(win_holder, "new-terminal"))]),
        menu_cls("Help", [act_cls("Quick Guide", _act(win_holder, "guide")), act_cls("Check for Updates…", _act(win_holder, "check-updates"))]),
    ]
