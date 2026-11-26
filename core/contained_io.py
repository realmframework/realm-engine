"""Bounded reads of regular files through an authorized directory boundary."""

from __future__ import annotations

import ctypes as ct
import os
import stat
import sys
from contextlib import contextmanager
from pathlib import Path

from core.windows_contained_io import open_windows_path, windows_file


@contextmanager
def _posix_directory(path: Path):
    if os.name == "nt":
        raise OSError("POSIX directory descriptors are unavailable.")
    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    current = os.open(path.anchor, directory_flags)
    try:
        for part in path.parts[1:]:
            child = os.open(part, directory_flags, dir_fd=current)
            os.close(current)
            current = child
        yield current
    finally:
        os.close(current)


@contextmanager
def _posix_file(root: Path, relative: Path):
    if os.name == "nt":
        raise OSError("POSIX directory descriptors are unavailable.")
    with _posix_directory(root / relative.parent) as directory:
        fd = os.open(relative.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        with os.fdopen(fd, "rb") as handle:
            yield handle


def _verify_windows_directory_identity(handle: int, path: Path) -> None:
    if os.name != "nt":
        raise OSError("The Windows filesystem API is unavailable.")
    get_path = ct.WinDLL("kernel32", use_last_error=True).GetFinalPathNameByHandleW
    get_path.argtypes = [ct.c_void_p, ct.c_wchar_p, ct.c_uint32, ct.c_uint32]
    get_path.restype = ct.c_uint32
    buffer = ct.create_unicode_buffer(32768)
    count = get_path(handle, buffer, len(buffer), 0)
    if not 0 < count < len(buffer) or Path(buffer.value.removeprefix('\\\\?\\')) != path:
        raise ValueError("Choose the full path on the original Windows drive.")


def approved_directory(path: Path) -> Path:
    """Validate the selected folder without adopting a redirect's destination."""
    absolute = path.absolute()
    if ".." in absolute.parts:
        raise ValueError("Select an explicit folder without parent-relative components.")
    if os.name == "nt":
        with open_windows_path(absolute, Path(), directory=True) as (handle, _):
            _verify_windows_directory_identity(handle, absolute)
            return absolute
    if sys.platform == "darwin" and absolute.parts[1:2] in {("var",), ("tmp",), ("etc",)}:
        if len(absolute.parts) == 2:
            raise ValueError("Select a specific folder within the system directory.")
        absolute = Path("/private") / absolute.relative_to("/")
    with _posix_directory(absolute):
        return absolute


def read_contained_file(root: Path, relative: Path, limit: int) -> bytes:
    """Read at most limit bytes. The caller supplies a previously canonicalized root."""
    if not root.is_absolute() or ".." in root.parts or relative.anchor or ".." in relative.parts or not relative.name:
        raise ValueError("File must stay within the selected folder")
    open_file = windows_file if os.name == "nt" else _posix_file
    with open_file(root, relative) as handle:
        info = os.fstat(handle.fileno())
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("Only regular files can be read")
        if info.st_size > limit or len(data := handle.read(limit + 1)) > limit:
            raise ValueError("File exceeds the read limit")
        return data
