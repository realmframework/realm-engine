"""Shared cross-platform subprocess utilities: macOS Finder PATH hydration, Win32 .cmd resolution & UTF-8."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from core.secrets import ENV_VARS as _SECRET_ENV_VARS

WIN_CREATE_NO_WINDOW = 0x08000000
_SENSITIVE_ENV_KEYS: frozenset[str] = frozenset({
    *_SECRET_ENV_VARS.values(),
    "REALM_LOCAL_API_TOKEN",
    "REALM_CHANNELS_WEBHOOK_TOKEN",
    "REALM_TELEGRAM_BOT_TOKEN",
    "REALM_IP_SALT",
    "REALM_CUSTOM_API_KEY",
    "REALM_COMPANION_SECRET",
    "REALM_DESKTOP_ACCESS_KEY",
    "GIT_EXTERNAL_DIFF",
    "GIT_SSH",
    "GIT_SSH_COMMAND",
    "GIT_ASKPASS",
    "SSH_ASKPASS",
    "GIT_CONFIG_PARAMETERS",
    "GIT_CONFIG_COUNT",
})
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


_DISALLOWED_AUTH_ENV_KEYS: frozenset[str] = _SENSITIVE_ENV_KEYS | frozenset({
    "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN", "GITHUB_TOKEN", "GH_TOKEN",
    "GITLAB_TOKEN", "NPM_TOKEN", "PYPI_API_TOKEN", "DATABASE_URL",
})


def is_disallowed_auth_env_var(name: str) -> bool:
    """Reject env var names that hold REALM internals, AI provider keys, or ambient cloud/VCS tokens."""
    clean = (name or "").strip().upper()
    return bool(clean) and (clean in _DISALLOWED_AUTH_ENV_KEYS or clean.startswith("REALM_"))


def sanitized_subprocess_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    """Return a copy of os.environ with REALM/provider API secrets and Git execution hooks stripped."""
    cleaned = {
        key: val
        for key, val in os.environ.items()
        if key.upper() not in _SENSITIVE_ENV_KEYS and not key.upper().startswith("GIT_CONFIG_KEY_") and not key.upper().startswith("GIT_CONFIG_VALUE_")
    }
    if extra:
        cleaned.update(extra)
    return cleaned


def safe_git_argv(args: list[str], *, allow_remote: bool = False) -> list[str]:
    """Prefix git invocations with config overrides that block untrusted repo .git/config code execution."""
    flags = [
        "git",
        "-c", "core.fsmonitor=false",
        "-c", "diff.external=",
        "-c", "core.pager=cat",
        "-c", "protocol.ext.allow=never",
    ]
    if not allow_remote:
        flags.extend([
            "-c", "core.sshCommand=false",
            "-c", "credential.helper=",
            "-c", f"core.hooksPath={os.devnull}",
        ])
    return [*flags, *args]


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
