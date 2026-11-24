"""Tests for Menu Bar / System Tray close handling, Launch at Login plist/desktop & workspace logo discovery."""

from __future__ import annotations

import json
import plistlib
import sys
from pathlib import Path

import pytest

from core import desktop_tray, pdf_fonts


def test_find_workspace_logo_ignores_symlinks_and_missing(tmp_path: Path) -> None:
    assert pdf_fonts.find_workspace_logo(tmp_path) is None
    real = tmp_path / "custom_logo.png"
    real.write_bytes(b"\x89PNG\r\n\x1a\n")
    assert pdf_fonts.find_workspace_logo(tmp_path) == real
    real.unlink()
    target = tmp_path / "other.png"
    target.write_bytes(b"\x89PNG\r\n\x1a\n")
    (tmp_path / "custom_logo.png").symlink_to(target)
    assert pdf_fonts.find_workspace_logo(tmp_path) is None


def test_minimize_to_tray_hides_window_instead_of_quitting(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "workspace.json").write_text(json.dumps({"minimize_to_tray": True}), encoding="utf-8")
    assert desktop_tray.is_minimize_to_tray_enabled(tmp_path) is True
    state = {"hidden": False, "quit": False, "tray_calls": 0}
    monkeypatch.setattr(desktop_tray, "_TRAY_INSTALLED", False)

    def _fake_tray(_w: object, _q: object, _u: str, *, on_main_thread: bool = False) -> bool:
        assert on_main_thread is True
        state["tray_calls"] += 1
        return True

    monkeypatch.setattr(desktop_tray, "start_macos_menu_bar", _fake_tray)

    class _FakeWin:
        confirm_close = False

        def evaluate_js(self, _code: str) -> bool:
            raise AssertionError("MUST NOT call evaluate_js inside closing callback (deadlocks Cocoa main thread)")

        def create_confirmation_dialog(self, _t: str, _m: str) -> bool:
            raise AssertionError("MUST NOT call create_confirmation_dialog inside closing callback (deadlocks Cocoa main thread)")

        def hide(self) -> None:
            state["hidden"] = True

    # Mid-session enablement installs macOS Menu Bar icon before hiding
    res = desktop_tray.handle_window_closing(_FakeWin(), tmp_path, lambda: state.__setitem__("quit", True), url="http://127.0.0.1:8000")
    assert res is False and state["hidden"] is True and state["quit"] is False
    if sys.platform == "darwin":
        assert state["tray_calls"] == 1

    # App Menu Quit (applicationShouldTerminate_) bypasses hide-to-tray AND runs cleanup even when confirm_close=True
    state["hidden"], state["quit"] = False, False
    monkeypatch.setattr(desktop_tray, "_is_macos_app_terminating", lambda: True)
    dirty_quit_win = _FakeWin()
    dirty_quit_win.confirm_close = True
    res_q = desktop_tray.handle_window_closing(dirty_quit_win, tmp_path, lambda: state.__setitem__("quit", True))
    assert res_q is None and state["hidden"] is False and state["quit"] is True
    monkeypatch.setattr(desktop_tray, "_is_macos_app_terminating", lambda: False)

    # On platforms without a native tray icon (Windows/Linux), never hide into an unrecoverable ghost window
    state["hidden"], state["quit"] = False, False
    monkeypatch.setattr(desktop_tray, "is_tray_supported", lambda: False)
    res_notray = desktop_tray.handle_window_closing(_FakeWin(), tmp_path, lambda: state.__setitem__("quit", True))
    assert res_notray is None and state["hidden"] is False and state["quit"] is True
    monkeypatch.setattr(desktop_tray, "is_tray_supported", lambda: sys.platform == "darwin")

    # If macOS tray cannot be installed, never trap the user with an invisible hidden window
    if sys.platform == "darwin":
        state["hidden"] = False
        state["quit"] = False
        monkeypatch.setattr(desktop_tray, "_TRAY_INSTALLED", False)
        monkeypatch.setattr(desktop_tray, "start_macos_menu_bar", lambda *a, **kw: False)
        res_fail = desktop_tray.handle_window_closing(_FakeWin(), tmp_path, lambda: state.__setitem__("quit", True))
        assert res_fail is None and state["hidden"] is False and state["quit"] is True

    # When disabled, window closes cleanly and invokes on_quit without touching evaluate_js
    state["quit"] = False
    (tmp_path / "workspace.json").write_text(json.dumps({"minimize_to_tray": False}), encoding="utf-8")
    res2 = desktop_tray.handle_window_closing(_FakeWin(), tmp_path, lambda: state.__setitem__("quit", True))
    assert res2 is None and state["quit"] is True

    # When confirm_close is True, closing defers server shutdown until pywebview confirms quit (events.closed)
    state["quit"] = False
    dirty_win = _FakeWin()
    dirty_win.confirm_close = True
    res3 = desktop_tray.handle_window_closing(dirty_win, tmp_path, lambda: state.__setitem__("quit", True))
    assert res3 is None and state["quit"] is False


def test_sync_launch_at_login_writes_and_removes_user_entry(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    if sys.platform == "win32":
        pytest.skip("POSIX LaunchAgent / XDG autostart test")
    monkeypatch.setattr(desktop_tray, "is_frozen", lambda: False)
    res_on = desktop_tray.sync_launch_at_login(True, data_dir=tmp_path / "data", exec_cmd=["/usr/bin/realm"], home=tmp_path)
    assert res_on["applied"] is True
    p = Path(str(res_on["path"]))
    assert p.is_file()
    if sys.platform == "darwin":
        data = plistlib.loads(p.read_bytes())
        assert data["Label"] == "org.realmframework.realm-engine" and data["AssociatedBundleIdentifiers"] == ["org.realmframework.realm-engine"]
        assert data["RunAtLoad"] is True and "/usr/bin/realm" in data["ProgramArguments"]

    res_off = desktop_tray.sync_launch_at_login(False, home=tmp_path)
    assert res_off["applied"] is True and not p.exists()
