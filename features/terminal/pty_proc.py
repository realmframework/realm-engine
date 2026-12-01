"""Low-level OS shell process helpers (fork-safe POSIX controlling PTY + Windows ConPTY/UTF-8 pipe)."""

from __future__ import annotations

import os
import shutil
import signal
import struct
import subprocess
import sys
from contextlib import suppress
from pathlib import Path

from core.subprocess_utils import hidden_popen_kwargs, win_creationflags

if sys.platform != "win32":
    import fcntl
    import pty
    import termios

_POSIX_CTTY_WRAPPER = 'exec <"$1" >"$1" 2>&1; shift; exec "$@"'


def default_shell() -> tuple[list[str], str]:
    if sys.platform == "win32":
        exe = shutil.which("pwsh") or shutil.which("powershell.exe") or os.environ.get("COMSPEC") or "cmd.exe"
        low = exe.lower()
        if "powershell" in low or "pwsh" in low:
            init = "[Console]::InputEncoding=[Console]::OutputEncoding=[Text.Encoding]::UTF8"
            return [exe, "-NoLogo", "-NoExit", "-Command", init], Path(exe).name
        return [exe, "/K", "chcp 65001 >nul"], Path(exe).name
    exe = os.environ.get("SHELL") or ("/bin/zsh" if Path("/bin/zsh").exists() else "/bin/sh")
    name = Path(exe).name
    flags = ["-l", "-i"] if sys.platform == "darwin" and name in {"zsh", "bash"} else ["-i"]
    return [exe, *flags], name


def set_winsize(fd: int, cols: int, rows: int) -> None:
    if sys.platform != "win32":
        with suppress(OSError):
            fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))


def spawn_shell(cwd: Path, cols: int, rows: int) -> tuple[subprocess.Popen[bytes], int | None, str]:
    argv, shell_name = default_shell()
    env = {
        **os.environ,
        "TERM": "xterm-256color",
        "COLORTERM": "truecolor",
        "CLICOLOR": "1",
        "FORCE_COLOR": "1",
        "PYTHONUTF8": "1",
        "REALM_WORKSPACE": str(cwd),
    }
    if sys.platform != "win32":
        master_fd, slave_fd = pty.openpty()
        set_winsize(master_fd, cols, rows)
        slave_name = ""
        with suppress(OSError):
            slave_name = os.ttyname(slave_fd)
        if slave_name and Path("/bin/sh").exists():
            r_fd, w_fd = os.pipe()
            try:
                cmd = ["/bin/sh", "-c", _POSIX_CTTY_WRAPPER, "--", slave_name, *argv]
                proc = subprocess.Popen(cmd, cwd=str(cwd), env=env, stdin=subprocess.DEVNULL, stdout=w_fd, stderr=subprocess.DEVNULL, start_new_session=True, close_fds=True)
            except Exception:
                os.close(r_fd)
                os.close(w_fd)
                os.close(master_fd)
                os.close(slave_fd)
                raise
            os.close(w_fd)
            with suppress(OSError):
                os.read(r_fd, 1)
            os.close(r_fd)
            os.close(slave_fd)
            return proc, master_fd, shell_name
        try:
            proc = subprocess.Popen(argv, cwd=str(cwd), env=env, stdin=slave_fd, stdout=slave_fd, stderr=slave_fd, start_new_session=True, close_fds=True)
        except Exception:
            os.close(master_fd)
            os.close(slave_fd)
            raise
        os.close(slave_fd)
        return proc, master_fd, shell_name
    proc = subprocess.Popen(
        argv,
        cwd=str(cwd),
        env=env,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        bufsize=0,
        creationflags=win_creationflags(),
    )
    return proc, None, shell_name


def resize_proc(proc: subprocess.Popen[bytes], master_fd: int | None, cols: int, rows: int) -> None:
    if master_fd is not None:
        set_winsize(master_fd, cols, rows)
        if sys.platform != "win32":
            with suppress(OSError):
                os.killpg(proc.pid, signal.SIGWINCH)


def terminate_proc(proc: subprocess.Popen[bytes], master_fd: int | None) -> None:
    if proc.poll() is None:
        if sys.platform != "win32":
            with suppress(OSError):
                os.killpg(proc.pid, signal.SIGTERM)
        else:
            with suppress(OSError, subprocess.SubprocessError):
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True, timeout=3, check=False, **hidden_popen_kwargs())
        with suppress(subprocess.TimeoutExpired):
            proc.wait(timeout=1.0)
        if proc.poll() is None:
            if sys.platform != "win32":
                with suppress(OSError):
                    os.killpg(proc.pid, signal.SIGKILL)
            with suppress(OSError):
                proc.kill()
    if master_fd is not None:
        with suppress(OSError):
            os.close(master_fd)
