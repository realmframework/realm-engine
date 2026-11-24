"""Cross-platform subprocess, PATH hydration, atomic replace retry & Rosetta 2 regression tests."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

import pytest

from core import db, local_ai_catalog, local_ai_paths, subprocess_utils


def test_hydrate_macos_path_adds_existing_homebrew_dirs(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    fake_bin = tmp_path / "hb_bin"
    fake_bin.mkdir()
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(subprocess_utils, "_MACOS_EXTRA_PATHS", (str(fake_bin), str(tmp_path / "missing")))
    monkeypatch.setenv("PATH", "/usr/bin:/bin")
    subprocess_utils.hydrate_macos_path()
    parts = os.environ["PATH"].split(os.pathsep)
    assert str(fake_bin) in parts
    assert str(tmp_path / "missing") not in parts


def test_resolve_command_argv_resolves_windows_wrappers(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setattr(shutil, "which", lambda cmd: r"C:\nodejs\npx.cmd" if cmd == "npx" else None)
    assert subprocess_utils.resolve_command_argv(["npx", "-y", "pkg"]) == [r"C:\nodejs\npx.cmd", "-y", "pkg"]
    assert subprocess_utils.resolve_command_argv(["unknown_bin", "arg"]) == ["unknown_bin", "arg"]


def test_replace_with_retry_recovers_from_transient_windows_av_lock(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    src = tmp_path / "a.tmp"
    dst = tmp_path / "a.json"
    src.write_text("ok", encoding="utf-8")
    calls = {"n": 0}
    real_replace = os.replace

    def flaky_replace(s: Path | str, d: Path | str) -> None:
        calls["n"] += 1
        if calls["n"] < 3:
            raise PermissionError("Defender scan lock")
        real_replace(s, d)

    monkeypatch.setattr(os, "name", "nt")
    monkeypatch.setattr(os, "replace", flaky_replace)
    db.replace_with_retry(src, dst, retries=4)
    assert calls["n"] == 3 and dst.read_text(encoding="utf-8") == "ok"


def test_rosetta_detection_and_arch_keyed_local_ai_bin_dir(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(local_ai_catalog.platform, "machine", lambda: "x86_64")
    monkeypatch.setattr(local_ai_catalog, "_is_macos_rosetta", lambda: True)
    assert local_ai_catalog.detect_platform_key() == "macos-arm64"
    # Explicit args stay deterministic without invoking sysctl
    assert local_ai_catalog.detect_platform_key("darwin", "x86_64") == "macos-x64"
    bdir = local_ai_paths.bin_dir(tmp_path, tag="b9999", platform_key="macos-arm64")
    assert bdir.name == "b9999-macos-arm64"
    assert local_ai_paths.bin_dir(tmp_path, tag="b9999", platform_key="macos-x64").name == "b9999-macos-x64"


def test_find_available_port_uses_deterministic_pool_before_ephemeral() -> None:
    import socket

    import desktop_app

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as blocker:
        blocker.bind(("127.0.0.1", 0))
        busy_port = int(blocker.getsockname()[1])
        picked = desktop_app.find_available_port(preferred=busy_port, host="127.0.0.1")
        assert busy_port < picked <= busy_port + 9

