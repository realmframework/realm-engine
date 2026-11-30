"""Bounded stdio subprocess I/O so rogue MCP servers cannot OOM REALM."""

from __future__ import annotations

import subprocess
import threading
from contextlib import suppress
from typing import IO, Any

MAX_STDIO_STDOUT_BYTES = 4 * 1024 * 1024
MAX_STDIO_STDERR_BYTES = 1024 * 1024


def _read_stream_capped(stream: IO[bytes] | None, limit: int, out: list[bytes]) -> None:
    if stream is None:
        return
    buf = bytearray()
    try:
        while True:
            chunk = stream.read(16384)
            if not chunk:
                break
            remaining = limit - len(buf)
            if remaining > 0:
                buf.extend(chunk[:remaining])
            if len(buf) >= limit:
                break
    except OSError:
        pass
    finally:
        with suppress(OSError):
            stream.close()
    out.append(bytes(buf))


def communicate_capped(
    proc: subprocess.Popen[Any],
    payload: bytes,
    timeout: float,
    *,
    max_stdout: int = MAX_STDIO_STDOUT_BYTES,
    max_stderr: int = MAX_STDIO_STDERR_BYTES,
) -> tuple[str, str]:
    """Write payload to stdin and read bounded stdout/stderr within timeout, killing on overrun."""
    out_chunks: list[bytes] = []
    err_chunks: list[bytes] = []
    t_out = threading.Thread(target=_read_stream_capped, args=(proc.stdout, max_stdout, out_chunks), daemon=True)
    t_err = threading.Thread(target=_read_stream_capped, args=(proc.stderr, max_stderr, err_chunks), daemon=True)
    t_out.start()
    t_err.start()
    if proc.stdin is not None:
        with suppress(OSError):
            proc.stdin.write(payload)
            proc.stdin.flush()
            proc.stdin.close()
    try:
        proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        with suppress(OSError):
            proc.kill()
        with suppress(OSError, subprocess.TimeoutExpired):
            proc.wait(timeout=1.0)
        t_out.join(timeout=0.5)
        t_err.join(timeout=0.5)
        raise
    t_out.join(timeout=1.0)
    t_err.join(timeout=1.0)
    stdout = (out_chunks[0] if out_chunks else b"").decode("utf-8", errors="replace")
    stderr = (err_chunks[0] if err_chunks else b"").decode("utf-8", errors="replace")
    return stdout, stderr
