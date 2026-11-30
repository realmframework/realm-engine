"""Connect the Windows GUI companion over a local, process-verified byte pipe."""

from __future__ import annotations

import sys
from collections.abc import Buffer, Callable
from contextlib import suppress
from ctypes import POINTER, Structure, byref, c_void_p, sizeof, wintypes
from io import RawIOBase
from subprocess import Popen, TimeoutExpired
from threading import Lock
from uuid import uuid4

if sys.platform != "win32":
    raise ImportError("Windows control pipes require Windows.")

import _winapi
from ctypes import WinDLL, get_last_error

_REJECT_REMOTE_CLIENTS = 0x08
_BUFFER_SIZE = 64 * 1024
_TIMEOUT_MS = 10_000
_INVALID_HANDLE = c_void_p(-1).value
_OWNER_ONLY_SDDL = "D:P(A;;GA;;;OW)(A;;GA;;;SY)"


class _SecurityAttributes(Structure):
    _fields_ = [("nLength", wintypes.DWORD), ("lpSecurityDescriptor", c_void_p), ("bInheritHandle", wintypes.BOOL)]


def _create_owner_pipe(name: str) -> int:
    advapi32, kernel32 = WinDLL("advapi32", use_last_error=True), WinDLL("kernel32", use_last_error=True)
    conv = advapi32.ConvertStringSecurityDescriptorToSecurityDescriptorW
    conv.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, POINTER(c_void_p), POINTER(wintypes.ULONG)]
    conv.restype = wintypes.BOOL
    sd = c_void_p()
    if not conv(_OWNER_ONLY_SDDL, 1, byref(sd), None):
        raise OSError(get_last_error(), "Could not build owner-only named pipe security descriptor.")
    try:
        sa = _SecurityAttributes(sizeof(_SecurityAttributes), sd, False)
        create = kernel32.CreateNamedPipeW
        create.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, POINTER(_SecurityAttributes)]
        create.restype = wintypes.HANDLE
        open_mode = _winapi.PIPE_ACCESS_DUPLEX | _winapi.FILE_FLAG_OVERLAPPED | _winapi.FILE_FLAG_FIRST_PIPE_INSTANCE
        handle = int(create(name, open_mode, _REJECT_REMOTE_CLIENTS, 1, _BUFFER_SIZE, _BUFFER_SIZE, 0, byref(sa)) or 0)
        if not handle or handle == _INVALID_HANDLE:
            raise OSError(get_last_error(), "Could not create owner-only Browser Pilot control pipe.")
        return handle
    finally:
        kernel32.LocalFree.argtypes = [c_void_p]
        kernel32.LocalFree(sd)


class ControlPipe(RawIOBase):
    def __init__(self, handle: int) -> None:
        super().__init__()
        self._handle = handle
        self._closing = Lock()

    def readinto(self, buffer: Buffer) -> int:
        target = memoryview(buffer).cast("B")
        try:
            with self._closing:
                if self.closed:
                    return 0
                operation, _ = _winapi.ReadFile(self._handle, len(target), overlapped=True)
            size, error = operation.GetOverlappedResult(True)
        except OSError as exc:
            if exc.winerror == _winapi.ERROR_BROKEN_PIPE:
                return 0
            raise
        if error == _winapi.ERROR_BROKEN_PIPE:
            return 0
        if error:
            raise OSError(error, "Browser control pipe read failed.")
        if (data := operation.getbuffer()) is not None:
            target[:size] = data
        return size

    def write(self, data: Buffer) -> int:
        with self._closing:
            if self.closed:
                raise BrokenPipeError("The browser control pipe is closed.")
            operation, _ = _winapi.WriteFile(self._handle, data, overlapped=True)
        if _winapi.WaitForSingleObject(operation.event, _TIMEOUT_MS) != _winapi.WAIT_OBJECT_0:
            operation.cancel()
            operation.GetOverlappedResult(True)
            self.close()
            raise TimeoutError("The Browser Pilot control pipe stopped accepting writes.")
        size, error = operation.GetOverlappedResult(True)
        if error:
            raise OSError(error, "Browser control pipe write failed.")
        return size

    def close(self) -> None:
        with self._closing:
            if not self.closed:
                super().close()
                with suppress(OSError, AttributeError):
                    cancel = WinDLL("kernel32", use_last_error=True).CancelIoEx
                    cancel.argtypes, cancel.restype = [wintypes.HANDLE, c_void_p], wintypes.BOOL
                    cancel(self._handle, None)
                _winapi.CloseHandle(self._handle)


def _client_pid(handle: int) -> int:
    lookup = WinDLL("kernel32", use_last_error=True).GetNamedPipeClientProcessId
    lookup.argtypes = [wintypes.HANDLE, wintypes.LPDWORD]
    lookup.restype = wintypes.BOOL
    pid = wintypes.DWORD()
    if not lookup(handle, byref(pid)):
        raise OSError("Could not identify the Browser Pilot pipe client.")
    return pid.value


def start(spawn: Callable[[str], Popen[bytes]]) -> tuple[Popen[bytes], ControlPipe, ControlPipe]:
    name = rf"\\.\pipe\realm-browser-{uuid4().hex}"
    handle = _create_owner_pipe(name)
    proc = None
    try:
        proc = spawn(name)
        connection = _winapi.ConnectNamedPipe(handle, overlapped=True)
        if _winapi.WaitForSingleObject(connection.event, _TIMEOUT_MS) != _winapi.WAIT_OBJECT_0:
            connection.cancel()
            connection.GetOverlappedResult(True)
            raise TimeoutError("The Browser Pilot control pipe was not connected.")
        _, error = connection.GetOverlappedResult(True)
        if error or _client_pid(handle) != proc.pid:
            raise ConnectionError("The Browser Pilot control pipe client is unexpected.")
        stream = ControlPipe(handle)
        return proc, stream, stream
    except BaseException:
        try:
            if proc is not None:
                with suppress(OSError, TimeoutExpired):
                    proc.terminate()
                    proc.wait(timeout=3)
        finally:
            _winapi.CloseHandle(handle)
        raise
