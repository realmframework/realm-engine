"""Native cross-platform desktop top menu bar (File, Workspace, Go, Terminal, Help + Open Recent)."""

from __future__ import annotations

import importlib
import json
from collections.abc import Callable
from contextlib import suppress
from pathlib import Path
from typing import Any

from core.file_types import REALM_RESERVED_ROOT_DIRS
from core.linked_vaults import load_linked_vaults

_MAX_RECENT = 12


def discover_recent_workspaces(data_dir: Path) -> list[tuple[str, str]]:
    """Return ``[(slug, display_label), ...]`` for linked project folders and managed workspaces."""
    items: list[tuple[str, str]] = []
    seen: set[str] = set()
    for slug, info in load_linked_vaults(data_dir).items():
        if slug not in seen:
            seen.add(slug)
            items.append((slug, str(info.get("label") or slug)))
    if data_dir.is_dir():
        try:
            for child in sorted(data_dir.iterdir(), key=lambda p: p.name.lower()):
                if not child.is_dir() or child.is_symlink() or child.name.startswith("."):
                    continue
                if child.name in REALM_RESERVED_ROOT_DIRS or child.name in seen:
                    continue
                if child.name == "knowledge_base" or (child / ".realm_area").is_file() or (child / "index.json").is_file():
                    seen.add(child.name)
                    items.append((child.name, child.name.replace("_", " ").replace("-", " ")))
        except OSError:
            pass
    return items[:_MAX_RECENT]


def dispatch_menu_action(win_holder: list[Any], action: str, arg: str = "") -> bool:
    """Trigger a frontend menu command safely on the active pywebview window."""
    if not win_holder:
        return False
    win = win_holder[0]
    if not hasattr(win, "evaluate_js"):
        return False
    script = f"window.realmDesktopMenu && window.realmDesktopMenu({json.dumps(action)}, {json.dumps(arg)});"
    with suppress(Exception):
        win.evaluate_js(script)
        return True
    return False


def _act(win_holder: list[Any], action: str, arg: str = "") -> Callable[[], None]:
    def _run() -> None:
        dispatch_menu_action(win_holder, action, arg)

    return _run


def build_app_menus(win_holder: list[Any], data_dir: Path) -> list[Any]:
    """Build native pywebview Menu hierarchy with dynamic Open Recent workspaces."""
    try:
        mod: Any = importlib.import_module("webview.menu")
        menu_cls, act_cls, sep_cls = mod.Menu, mod.MenuAction, mod.MenuSeparator
    except Exception:
        return []

    recent_entries = discover_recent_workspaces(data_dir)
    recent_items: list[Any] = (
        [act_cls(label, _act(win_holder, "open-area", slug)) for slug, label in recent_entries]
        if recent_entries
        else [act_cls("No Recent Workspaces", lambda: None)]
    )

    return [
        menu_cls("__app__", [act_cls("Settings…", _act(win_holder, "settings"))]),
        menu_cls(
            "File",
            [
                act_cls("New Chat", _act(win_holder, "new-chat")),
                act_cls("New Note…", _act(win_holder, "new-note")),
                sep_cls(),
                act_cls("Open Folder…", _act(win_holder, "open-folder")),
                act_cls("Add Folder to Workspace…", _act(win_holder, "add-folder")),
                act_cls("New Blank Workspace…", _act(win_holder, "new-workspace")),
                menu_cls("Open Recent", recent_items),
                sep_cls(),
                act_cls("Save File", _act(win_holder, "save-file")),
                act_cls("Close Tab", _act(win_holder, "close-tab")),
                act_cls("Close Workspace", _act(win_holder, "close-workspace")),
                sep_cls(),
                act_cls("Settings…", _act(win_holder, "settings")),
            ],
        ),
        menu_cls(
            "Workspace",
            [
                act_cls("Chat & Home", _act(win_holder, "section", "chat")),
                act_cls("Files Explorer", _act(win_holder, "section", "files")),
                act_cls("Library", _act(win_holder, "section", "library")),
                act_cls("2D Knowledge Graph", _act(win_holder, "section", "graph")),
                sep_cls(),
                act_cls("Split Chat Right", _act(win_holder, "split-chat")),
                act_cls("Built-In Browser", _act(win_holder, "browser")),
                sep_cls(),
                act_cls("Toggle Left Sidebar", _act(win_holder, "toggle-left")),
                act_cls("Toggle Right Sidebar (Copilot)", _act(win_holder, "toggle-right")),
                act_cls("Toggle Bottom Panel", _act(win_holder, "toggle-bottom")),
                sep_cls(),
                act_cls("Modules Hub", _act(win_holder, "modules")),
                act_cls("Profile & Memory", _act(win_holder, "memory")),
            ],
        ),
        menu_cls(
            "Go",
            [
                act_cls("Quick Search & Commands…", _act(win_holder, "quick-search")),
                act_cls("Reveal Active File", _act(win_holder, "reveal-file")),
                act_cls("Agents & Answer Formats", _act(win_holder, "section", "studio")),
            ],
        ),
        menu_cls(
            "Terminal",
            [
                act_cls("Toggle Terminal", _act(win_holder, "terminal")),
                act_cls("New Terminal Tab", _act(win_holder, "new-terminal")),
            ],
        ),
        menu_cls("Help", [act_cls("Quick Guide", _act(win_holder, "guide"))]),
    ]
