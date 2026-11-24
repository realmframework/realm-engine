"""Cross-platform OS helpers for Built-in Private AI sidecar safety, cores & cleanup."""

from __future__ import annotations

import ctypes
import os
import signal
import subprocess
import sys
from pathlib import Path
from typing import Any

_CACHED_CORES: int | None = None
_JOB_LIMIT_KILL_ON_CLOSE = 0x00002000
_JOB_EXTENDED_LIMIT_INFO = 9
_WIN_CREATE_NO_WINDOW = 0x08000000
_WIN_BELOW_NORMAL_PRIORITY = 0x00004000


def detect_physical_cores() -> int:
    """Return physical performance cores (Apple Silicon P-cores aware, safe fallback)."""
    global _CACHED_CORES
    if not os.environ.get("PYTEST_CURRENT_TEST") and _CACHED_CORES is not None:
        return _CACHED_CORES
    detected = 0
    if sys.platform == "darwin":
        for key in ("hw.perflevel0.physicalcpu", "hw.physicalcpu"):
            try:
                out = subprocess.run(["sysctl", "-n", key], capture_output=True, text=True, timeout=1, check=True)
                if (val := int(out.stdout.strip())) > 0:
                    detected = val
                    break
            except (OSError, ValueError, subprocess.SubprocessError):
                continue
    if detected <= 0:
        detected = max(2, (os.cpu_count() or 4) // 2)
    if not os.environ.get("PYTEST_CURRENT_TEST"):
        _CACHED_CORES = detected
    return detected


def popen_platform_kwargs() -> dict[str, Any]:
    """Return fork-safe subprocess kwargs hiding console windows on Windows."""
    if sys.platform == "win32":
        return {"creationflags": _WIN_CREATE_NO_WINDOW | _WIN_BELOW_NORMAL_PRIORITY}
    return {"start_new_session": True}


def lower_process_priority(pid: int) -> None:
    """Lower child process scheduling priority post-spawn without unsafe POSIX preexec_fn."""
    if sys.platform != "win32" and pid > 1:
        setprio, prio_proc = getattr(os, "setpriority", None), getattr(os, "PRIO_PROCESS", None)
        if callable(setprio) and prio_proc is not None:
            try:
                setprio(prio_proc, pid, 10)
            except OSError:
                pass
def attach_windows_job_object(proc_handle: int) -> int | None:
    """Bind a child process on Windows to a Job Object that kills it if REALM exits."""
    loader = getattr(ctypes, "windll", None) if (sys.platform == "win32" and proc_handle) else None
    if loader is None:
        return None
    try:
        k32 = loader.kernel32
        k32.CreateJobObjectW.argtypes, k32.CreateJobObjectW.restype = [ctypes.c_void_p, ctypes.c_wchar_p], ctypes.c_void_p
        k32.SetInformationJobObject.argtypes, k32.SetInformationJobObject.restype = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32], ctypes.c_int
        k32.AssignProcessToJobObject.argtypes, k32.AssignProcessToJobObject.restype = [ctypes.c_void_p, ctypes.c_void_p], ctypes.c_int
        k32.CloseHandle.argtypes, k32.CloseHandle.restype = [ctypes.c_void_p], ctypes.c_int
        job = int(k32.CreateJobObjectW(None, None) or 0)
        if not job:
            return None
        # JOBOBJECT_EXTENDED_LIMIT_INFORMATION (144 bytes on 64-bit; LimitFlags at offset 16)
        buf = ctypes.create_string_buffer(144)
        ctypes.c_uint32.from_buffer(buf, 16).value = _JOB_LIMIT_KILL_ON_CLOSE
        ok = k32.SetInformationJobObject(ctypes.c_void_p(job), _JOB_EXTENDED_LIMIT_INFO, buf, len(buf))
        if not ok or not k32.AssignProcessToJobObject(ctypes.c_void_p(job), ctypes.c_void_p(proc_handle)):
            k32.CloseHandle(ctypes.c_void_p(job))
            return None
        return job
    except (OSError, AttributeError, ValueError):
        return None
def close_windows_job_object(job_handle: int | None) -> None:
    loader = getattr(ctypes, "windll", None) if (sys.platform == "win32" and job_handle) else None
    if loader is not None:
        try:
            k32 = loader.kernel32
            k32.CloseHandle.argtypes, k32.CloseHandle.restype = [ctypes.c_void_p], ctypes.c_int
            k32.CloseHandle(ctypes.c_void_p(job_handle))
        except (OSError, AttributeError):
            pass


def _pid_is_llama_server(pid: int) -> bool:
    if pid <= 1:
        return False
    try:
        if sys.platform == "win32":
            res = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"], capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=_WIN_CREATE_NO_WINDOW, timeout=2, check=False)
            return "llama-server" in res.stdout.lower()
        res = subprocess.run(["ps", "-p", str(pid), "-o", "comm="], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=2, check=False)
        return "llama-server" in res.stdout.lower()
    except (OSError, subprocess.SubprocessError):
        return False


def write_pid_file(pid_path: Path, pid: int) -> None:
    if pid_path.is_symlink():
        return
    pid_path.parent.mkdir(parents=True, exist_ok=True)
    pid_path.write_text(f"{pid}\n", encoding="utf-8")


def reap_stale_sidecar(data_dir: Path) -> bool:
    """Terminate an orphaned llama-server process left over from a previous crash."""
    pid_path = data_dir / "runtime" / "local_ai" / "llama-server.pid"
    if not pid_path.is_file() or pid_path.is_symlink():
        return False
    killed = False
    try:
        pid = int(pid_path.read_text(encoding="utf-8").strip())
        if _pid_is_llama_server(pid):
            if sys.platform == "win32":
                subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True, creationflags=_WIN_CREATE_NO_WINDOW, timeout=3, check=False)
            else:
                os.kill(pid, signal.SIGTERM)
            killed = True
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    finally:
        pid_path.unlink(missing_ok=True)
    return killed


def terminate_process(proc: subprocess.Popen[Any] | None, pid_path: Path | None = None, job_handle: int | None = None, timeout: float = 4.0) -> None:
    """Gracefully terminate a child process with hard-kill fallback and handle cleanup."""
    if proc is not None and proc.poll() is None:
        try:
            proc.terminate()
            proc.wait(timeout=timeout)
        except (OSError, subprocess.TimeoutExpired):
            try:
                proc.kill()
                proc.wait(timeout=2.0)
            except (OSError, subprocess.SubprocessError):
                pass
    close_windows_job_object(job_handle)
    if pid_path is not None and not pid_path.is_symlink():
        pid_path.unlink(missing_ok=True)
