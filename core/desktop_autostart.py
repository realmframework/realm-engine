"""Cross-platform user-level Launch-at-Login helpers (macOS LaunchAgent, Windows HKCU Run, Linux XDG)."""

from __future__ import annotations

import os
import plistlib
import subprocess
import sys
from contextlib import suppress
from pathlib import Path

from core.db import atomic_write_bytes, atomic_write_text
from core.runtime import bundle_root

MAC_LAUNCH_LABEL = "org.realm.engine"


def launch_agent_path(home: Path | None = None) -> Path:
    base = (home or Path.home()).resolve()
    if sys.platform == "darwin":
        return base / "Library" / "LaunchAgents" / f"{MAC_LAUNCH_LABEL}.plist"
    return base / ".config" / "autostart" / "realm-engine.desktop"


def sync_launch_at_login(
    enabled: bool,
    *,
    is_frozen_app: bool,
    data_dir: Path | None = None,
    exec_cmd: list[str] | None = None,
    home: Path | None = None,
) -> dict[str, object]:
    """Enable or disable user-level Launch at Login."""
    default_cmd = [sys.executable] if is_frozen_app else [sys.executable, str((bundle_root() / "desktop_app.py").resolve())]
    cmd = list(exec_cmd or default_cmd)
    if data_dir is not None and not is_frozen_app:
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
        plist_data = {"Label": MAC_LAUNCH_LABEL, "ProgramArguments": cmd, "RunAtLoad": True, "KeepAlive": False}
        atomic_write_bytes(target, plistlib.dumps(plist_data, fmt=plistlib.FMT_XML))
    else:
        exec_line = " ".join(f'"{a}"' if " " in a else a for a in cmd)
        atomic_write_text(
            target,
            f"[Desktop Entry]\nType=Application\nName=REALM Engine\nExec={exec_line}\nX-GNOME-Autostart-enabled=true\n",
        )
    if os.name != "nt":
        with suppress(OSError):
            os.chmod(target, 0o600)
    return {"enabled": True, "platform": sys.platform, "path": str(target), "applied": True}
