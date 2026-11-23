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


def test_minimize_to_tray_hides_window_instead_of_quitting(tmp_path: Path) -> None:
    (tmp_path / "workspace_config.json").write_text(json.dumps({"minimize_to_tray": True}), encoding="utf-8")
    assert desktop_tray.is_minimize_to_tray_enabled(tmp_path) is True
    state = {"hidden": False, "quit": False}

    class _FakeWin:
        def evaluate_js(self, _code: str) -> bool:
            return False

        def hide(self) -> None:
            state["hidden"] = True

    res = desktop_tray.handle_window_closing(_FakeWin(), tmp_path, lambda: state.__setitem__("quit", True))
    assert res is False and state["hidden"] is True and state["quit"] is False

    # When disabled, window closes cleanly and invokes on_quit
    (tmp_path / "workspace_config.json").write_text(json.dumps({"minimize_to_tray": False}), encoding="utf-8")
    res2 = desktop_tray.handle_window_closing(_FakeWin(), tmp_path, lambda: state.__setitem__("quit", True))
    assert res2 is None and state["quit"] is True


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
        assert data["Label"] == "org.realm.engine" and data["RunAtLoad"] is True and "/usr/bin/realm" in data["ProgramArguments"]

    res_off = desktop_tray.sync_launch_at_login(False, home=tmp_path)
    assert res_off["applied"] is True and not p.exists()
