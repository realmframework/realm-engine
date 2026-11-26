"""Open a local Windows file one component at a time without following reparse points."""

from __future__ import annotations

import ctypes as ct
import errno
import ntpath
import os
import re
import struct
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path, PureWindowsPath
from typing import IO, Any

_READ_DATA, _TRAVERSE, _READ_ATTRIBUTES, _SYNCHRONIZE = 1, 0x20, 0x80, 0x100000
_SHARE_READ_WRITE, _OPEN_EXISTING = 3, 1
_OPEN_REPARSE_POINT, _SYNCHRONOUS = 0x200000, 0x20
_DIRECTORY, _REPARSE_POINT = 0x10, 0x400
_FILE_ATTRIBUTE_TAG_INFO, _DISK = 9, 1
_DRIVE_ROOT = re.compile(r"[a-zA-Z]:\\\Z")
_INVALID_COMPONENT = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_is_reserved = getattr(ntpath, "isreserved", lambda name: PureWindowsPath(name).is_reserved())


class _UnicodeString(ct.Structure):
    _fields_ = [("length", ct.c_uint16), ("capacity", ct.c_uint16), ("buffer", ct.c_void_p)]


class _ObjectAttributes(ct.Structure):
    _fields_ = [
        ("length", ct.c_uint32), ("root", ct.c_void_p), ("name", ct.POINTER(_UnicodeString)),
        ("attributes", ct.c_uint32), ("security", ct.c_void_p), ("quality", ct.c_void_p),
    ]


class _IoStatus(ct.Structure):
    _fields_ = [("status", ct.c_void_p), ("information", ct.c_size_t)]


def _bind(library: Any, name: str, result: Any, *args: Any) -> Any:
    function = getattr(library, name)
    function.restype = result
    function.argtypes = list(args)
    return function


def _native() -> tuple[Any, Any, Any, Any, Any, Any]:
    if os.name != "nt":
        raise OSError("The Windows filesystem API is unavailable.")
    kernel, ntdll = ct.WinDLL("kernel32", use_last_error=True), ct.WinDLL("ntdll")
    ptr, ulong = ct.c_void_p, ct.c_uint32
    return (
        _bind(ntdll, "NtCreateFile", ct.c_int32, ct.POINTER(ptr), ulong, ct.POINTER(_ObjectAttributes), ct.POINTER(_IoStatus), ptr, ulong, ulong, ulong, ulong, ptr, ulong),
        _bind(ntdll, "RtlNtStatusToDosError", ulong, ct.c_int32),
        _bind(kernel, "GetFileInformationByHandleEx", ct.c_int32, ptr, ct.c_int32, ptr, ulong),
        _bind(kernel, "GetFileType", ulong, ptr),
        _bind(kernel, "CloseHandle", ct.c_int32, ptr),
        _bind(kernel, "GetDriveTypeW", ulong, ct.c_wchar_p),
    )


def windows_components(root: PureWindowsPath, relative: PureWindowsPath) -> tuple[str, tuple[str, ...]]:
    if not _DRIVE_ROOT.fullmatch(root.anchor) or relative.anchor:
        raise ValueError("Choose a folder on a local Windows drive.")
    parts = (*root.parts[1:], *relative.parts)
    if any(part in {".", ".."} or part.endswith((" ", ".")) or _INVALID_COMPONENT.search(part) or _is_reserved(part) for part in parts):
        raise ValueError("The selected folder or filename is unsupported.")
    return root.anchor, parts


def _open_component(api: tuple[Any, ...], name: str, parent: int | None, access: int) -> int:
    create, to_error = api[:2]
    encoded = name.encode("utf-16-le")
    if len(encoded) > 65532:
        raise ValueError("Windows pathname is too long.")
    buffer = ct.create_string_buffer(encoded + b"\0\0")
    text = _UnicodeString(len(encoded), len(encoded) + 2, ct.addressof(buffer))
    attrs = _ObjectAttributes(ct.sizeof(_ObjectAttributes), parent, ct.pointer(text), 0x40, None, None)
    handle, status = ct.c_void_p(), _IoStatus()
    rc = create(ct.byref(handle), access | _READ_ATTRIBUTES | _SYNCHRONIZE, ct.byref(attrs), ct.byref(status),
                None, 0, _SHARE_READ_WRITE, _OPEN_EXISTING, _OPEN_REPARSE_POINT | _SYNCHRONOUS, None, 0)
    if rc < 0 or handle.value is None:
        error = errno.ENOENT if to_error(rc) in {2, 3} else errno.EIO
        raise OSError(error, "Unable to open a contained Windows path component.")
    return handle.value


@contextmanager
def open_windows_path(root: Path | PureWindowsPath, relative: Path | PureWindowsPath, *, directory: bool) -> Iterator[tuple[int, Any]]:
    drive, parts = windows_components(PureWindowsPath(root), PureWindowsPath(relative))
    api = _native()
    _, _, info, file_type, close, drive_type = api
    if drive_type(drive) not in {2, 3, 6}:
        raise ValueError("Choose a folder on a local Windows drive.")
    opened: list[int] = []
    try:
        names = ("\\??\\" + drive, *parts)
        for index, name in enumerate(names):
            access = _TRAVERSE if index < len(names) - 1 else _READ_DATA
            handle = _open_component(api, name, opened[-1] if opened else None, access)
            opened.append(handle)
            tags = (ct.c_uint32 * 2)()
            if not info(handle, _FILE_ATTRIBUTE_TAG_INFO, ct.byref(tags), ct.sizeof(tags)):
                raise OSError(errno.EIO, "Unable to verify Windows file attributes.")
            need_directory = directory or index < len(names) - 1
            if tags[1] or tags[0] & _REPARSE_POINT or bool(tags[0] & _DIRECTORY) != need_directory or file_type(handle) != _DISK:
                raise ValueError("Reparse points and non-disk entries are excluded from contained reads.")
        yield opened[-1], opened
    finally:
        for handle in reversed(opened):
            close(handle)


@contextmanager
def windows_file(root: Path, relative: Path) -> Iterator[IO[bytes]]:
    if os.name != "nt":
        raise OSError("The Windows filesystem API is unavailable.")
    import msvcrt

    with open_windows_path(root, relative, directory=False) as (handle, owned):
        fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
        owned.pop()  # The CRT now owns precisely the checked handle.
        with os.fdopen(fd, "rb") as stream:
            yield stream

def windows_directory_entries(directory: Path) -> Iterator[tuple[str, bool]]:
    """Enumerate names from a checked directory handle without following junctions."""
    if os.name != "nt":
        raise OSError("The Windows filesystem API is unavailable.")
    info = _native()[2]
    buffer = ct.create_string_buffer(65536)
    with open_windows_path(directory, Path(), directory=True) as (handle, _):
        mode = 15  # FileFullDirectoryRestartInfo
        while info(handle, mode, buffer, len(buffer)):
            mode, offset = 14, 0  # FileFullDirectoryInfo
            while offset + 68 <= len(buffer):
                next_offset = struct.unpack_from("<I", buffer, offset)[0]
                attrs, size = struct.unpack_from("<II", buffer, offset + 56)
                end = offset + 68 + size
                if size % 2 or end > len(buffer) or (next_offset and (next_offset % 8 or not end <= offset + next_offset <= len(buffer) - 68)):
                    raise OSError(errno.EIO, "Invalid Windows directory entry.")
                name = bytes(buffer[offset + 68:end]).decode("utf-16-le")
                if name not in {".", ".."} and not attrs & _REPARSE_POINT:
                    yield name, bool(attrs & _DIRECTORY)
                if not next_offset:
                    break
                offset += next_offset
        if ct.get_last_error() not in {2, 18}:  # Empty directory / no further files.
            raise OSError(errno.EIO, "Unable to enumerate the contained Windows directory.")
