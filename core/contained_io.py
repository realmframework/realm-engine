"""Bounded reads of regular files through an authorized directory boundary."""

from __future__ import annotations

import os
import stat
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def _posix_file(root: Path, relative: Path):
    if os.name == "nt":
        raise OSError("POSIX directory descriptors are unavailable.")
    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    current = os.open(root.anchor, directory_flags)
    try:
        for part in (*root.parts[1:], *relative.parts[:-1]):
            child = os.open(part, directory_flags, dir_fd=current)
            os.close(current)
            current = child
        fd = os.open(relative.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=current)
        with os.fdopen(fd, "rb") as handle:
            yield handle
    finally:
        os.close(current)


def _windows_handle_path(fd: int) -> Path:
    import ctypes
    import msvcrt
    from ctypes import wintypes

    win_dll = getattr(ctypes, "WinDLL", None)
    os_handle = getattr(msvcrt, "get_osfhandle", None)
    if win_dll is None or os_handle is None:
        raise OSError("Windows file handle validation is unavailable")
    get_path = win_dll("kernel32", use_last_error=True).GetFinalPathNameByHandleW
    get_path.argtypes = [wintypes.HANDLE, wintypes.LPWSTR, wintypes.DWORD, wintypes.DWORD]
    get_path.restype = wintypes.DWORD
    buffer = ctypes.create_unicode_buffer(32768)
    count = get_path(os_handle(fd), buffer, len(buffer), 0)
    if not 0 < count < len(buffer):
        raise OSError("Unable to verify the opened file path")
    name = buffer.value
    return Path("//" + name[8:] if name.startswith("\\\\?\\UNC\\") else name.removeprefix("\\\\?\\"))


@contextmanager
def _windows_file(root: Path, relative: Path):
    path = root / relative
    with path.open("rb") as handle:
        if _windows_handle_path(handle.fileno()) != path:
            raise ValueError("The opened file does not match the authorized path")
        yield handle


def read_contained_file(root: Path, relative: Path, limit: int) -> bytes:
    """Read at most limit bytes. The caller supplies a previously canonicalized root."""
    if not root.is_absolute() or ".." in root.parts or relative.anchor or ".." in relative.parts or not relative.name:
        raise ValueError("File must stay within the selected folder")
    open_file = _windows_file if os.name == "nt" else _posix_file
    with open_file(root, relative) as handle:
        info = os.fstat(handle.fileno())
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("Only regular files can be read")
        if info.st_size > limit or len(data := handle.read(limit + 1)) > limit:
            raise ValueError("File exceeds the read limit")
        return data
