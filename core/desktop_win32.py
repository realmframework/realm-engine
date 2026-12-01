"""Windows-specific desktop helpers: Inno AppMutex, safe console=False stdio & WebView2/.NET check."""

from __future__ import annotations

import os
import sys
from contextlib import suppress

WIN_APP_MUTEX_NAME = "REALMEngineSingleInstanceMutex"
_DOTNET_462_MIN_RELEASE = 394802
_WEBVIEW2_GUID = "{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"


def acquire_win_app_mutex() -> int | None:
    """Create the Win32 named mutex expected by Inno Setup AppMutex to block locked upgrades."""
    if sys.platform != "win32":
        return None
    try:
        import ctypes

        if (loader := getattr(ctypes, "windll", None)) is None:
            return None
        k32 = loader.kernel32
        k32.CreateMutexW.argtypes, k32.CreateMutexW.restype = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p], ctypes.c_void_p
        return int(k32.CreateMutexW(None, 0, WIN_APP_MUTEX_NAME) or 0) or None
    except (OSError, AttributeError, ValueError):
        return None


def release_win_app_mutex(handle: int | None) -> None:
    """Release the Win32 named mutex handle cleanly on shutdown."""
    if sys.platform != "win32" or not handle:
        return
    try:
        import ctypes

        if (loader := getattr(ctypes, "windll", None)) is not None:
            k32 = loader.kernel32
            k32.CloseHandle.argtypes, k32.CloseHandle.restype = [ctypes.c_void_p], ctypes.c_int
            k32.CloseHandle(ctypes.c_void_p(handle))
    except (OSError, AttributeError):
        pass


def ensure_safe_stdio() -> None:
    """Guarantee writable sys.stdout/sys.stderr in Windows console=False builds before CLI parsing."""
    if sys.stdout is not None and sys.stderr is not None:
        return
    if sys.platform == "win32":
        with suppress(Exception):
            import ctypes

            if (k32 := getattr(getattr(ctypes, "windll", None), "kernel32", None)) is not None and k32.AttachConsole(-1):
                if sys.stdout is None:
                    sys.stdout = open("CONOUT$", "w", encoding="utf-8", errors="replace")  # noqa: SIM115
                if sys.stderr is None:
                    sys.stderr = open("CONOUT$", "w", encoding="utf-8", errors="replace")  # noqa: SIM115
                return
    devnull = open(os.devnull, "w", encoding="utf-8")  # noqa: SIM115
    if sys.stdout is None:
        sys.stdout = devnull
    if sys.stderr is None:
        sys.stderr = devnull


def has_windows_webview2() -> bool:
    """Verify both Microsoft Edge WebView2 Runtime AND .NET >= 4.6.2 (preventing silent MSHTML/IE11)."""
    if sys.platform != "win32":
        return True
    try:
        import winreg

        wv2_roots = (
            (winreg.HKEY_CURRENT_USER, rf"Software\Microsoft\EdgeUpdate\Clients\{_WEBVIEW2_GUID}"),
            (winreg.HKEY_LOCAL_MACHINE, rf"SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{_WEBVIEW2_GUID}"),
        )
        has_wv2 = False
        for hive, subkey in wv2_roots:
            try:
                with winreg.OpenKey(hive, subkey) as key:
                    val, _ = winreg.QueryValueEx(key, "pv")
                    if str(val).strip() and str(val).strip() != "0.0.0.0":
                        has_wv2 = True
                        break
            except OSError:
                continue
        if not has_wv2:
            return False
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full") as key:
            release, _ = winreg.QueryValueEx(key, "Release")
            return int(release) >= _DOTNET_462_MIN_RELEASE
    except ImportError:
        return True
    except (OSError, ValueError):
        return False


def focus_windows_window(title: str = "REALM Engine") -> bool:
    """Bring an existing Windows REALM Engine native window to the foreground."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes

        if (user32 := getattr(getattr(ctypes, "windll", None), "user32", None)) is None:
            return False
        hwnd = user32.FindWindowW(None, title)
        if not hwnd:
            return False
        user32.ShowWindow(hwnd, 9)  # SW_RESTORE
        user32.SetForegroundWindow(hwnd)
        return True
    except (OSError, AttributeError, ValueError):
        return False
