"""Keep an explicitly opted-in native Mac profile responsive while the system is awake."""

import importlib
import sys
from collections.abc import Callable
from pathlib import Path
from threading import Lock
from typing import Any

from core.logging_config import get_logger

_LOCK = Lock()
_PROFILE: Path | None = None
_ACTIVITY: tuple[Any, object] | None = None


def _set_activity(enabled: bool) -> None:
    global _ACTIVITY
    if enabled == (_ACTIVITY is not None):
        return
    try:
        if _ACTIVITY is not None:
            info, token = _ACTIVITY
            info.endActivity_(token)
            _ACTIVITY = None
            return
        foundation = importlib.import_module("Foundation")
        info = foundation.NSProcessInfo.processInfo()
        # Keep macOS in control of system sleep, display sleep, and process termination.
        options = foundation.NSActivityUserInitiatedAllowingIdleSystemSleep & ~(
            foundation.NSActivityAutomaticTerminationDisabled | foundation.NSActivitySuddenTerminationDisabled
        )
        token = info.beginActivityWithOptions_reason_(options, "REALM menu bar and scheduled work")
        if token is not None:
            _ACTIVITY = (info, token)
    except (AttributeError, ImportError, OSError, RuntimeError):
        get_logger("desktop").warning("Could not update the macOS menu bar activity.")


def start_profile(root: Path, read_preference: Callable[[Path], bool]) -> None:
    global _PROFILE
    if sys.platform != "darwin":
        return
    with _LOCK:
        _PROFILE = root
        _set_activity(read_preference(root))


def update_preference(root: Path, enabled: bool) -> None:
    with _LOCK:
        if root == _PROFILE:
            _set_activity(enabled)


def stop_profile(root: Path) -> None:
    global _PROFILE
    with _LOCK:
        if root == _PROFILE:
            _set_activity(False)
            _PROFILE = None
