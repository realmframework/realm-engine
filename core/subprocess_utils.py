"""Shared cross-platform subprocess utilities: macOS Finder PATH hydration, Win32 .cmd resolution & UTF-8."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

WIN_CREATE_NO_WINDOW = 0x08000000
_MACOS_EXTRA_PATHS = (
    "/opt/homebrew/bin",
    "/opt/homebrew/sbin",
    "/usr/local/bin",
    "/usr/local/sbin",
)


def hydrate_macos_path() -> None:
    """Append Homebrew & user tool directories when macOS Finder/LaunchAgent starts with minimal PATH."""
    if sys.platform != "darwin":
        return
    home = Path.home()
    extras = [*_MACOS_EXTRA_PATHS, str(home / ".local" / "bin"), str(home / ".cargo" / "bin")]
    current = [p for p in os.environ.get("PATH", "").split(os.pathsep) if p]
    seen = set(current)
    for candidate in extras:
        if candidate not in seen and Path(candidate).is_dir():
            current.append(candidate)
            seen.add(candidate)
    if current:
        os.environ["PATH"] = os.pathsep.join(current)


def win_creationflags() -> int:
    """Return CREATE_NO_WINDOW on Windows and 0 on POSIX so GUI apps never flash console windows."""
    return WIN_CREATE_NO_WINDOW if sys.platform == "win32" else 0


def hidden_popen_kwargs() -> dict[str, Any]:
    """Return creationflags=CREATE_NO_WINDOW on Windows so GUI apps never flash console windows."""
    return {"creationflags": WIN_CREATE_NO_WINDOW} if sys.platform == "win32" else {}


def resolve_command_argv(argv: list[str]) -> list[str]:
    """Resolve executable wrappers (.cmd/.bat/.exe) on Windows so shell=False can invoke npm/npx/etc."""
    if not argv:
        return argv
    head = argv[0]
    if sys.platform == "win32" and not Path(head).is_absolute():
        if resolved := shutil.which(head):
            return [resolved, *argv[1:]]
    return list(argv)


def run_utf8(
    argv: list[str],
    *,
    cwd: Path | str | None = None,
    timeout: float = 30.0,
    env: dict[str, str] | None = None,
    check: bool = False,
) -> subprocess.CompletedProcess[str]:
    """Run a subprocess safely across OSes (resolved .cmd, CREATE_NO_WINDOW, UTF-8 with replacement)."""
    return subprocess.run(
        resolve_command_argv(argv),
        cwd=str(cwd) if cwd is not None else None,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        shell=False,
        check=check,
        **hidden_popen_kwargs(),
    )
