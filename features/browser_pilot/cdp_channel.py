"""Private, inherited Chromium DevTools pipes with bounded response dispatch."""

from __future__ import annotations

import itertools
import json
import os
import queue
import subprocess
import sys
import threading
from collections.abc import Iterable
from contextlib import suppress
from typing import IO, Any

from core.subprocess_utils import win_creationflags

_MAX_FRAME = 8 * 1024 * 1024
_LAUNCH_LOCK = threading.Lock()


def start_process(args: list[str]) -> tuple[subprocess.Popen[bytes], IO[bytes], IO[bytes]]:
    if sys.platform != "win32":
        argv = ["/bin/sh", "-c", 'exec 3<&0 4>&1; exec "$@" 0</dev/null 1>/dev/null', "realm-browser", *args]
        proc = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, start_new_session=True, bufsize=0)
        assert proc.stdin is not None and proc.stdout is not None
        return proc, proc.stdout, proc.stdin

    import msvcrt

    child_in, parent_out = os.pipe()
    parent_in, child_out = os.pipe()
    try:
        with _LAUNCH_LOCK:
            handles = [msvcrt.get_osfhandle(fd) for fd in (child_in, child_out)]
            for handle in handles:
                os.set_handle_inheritable(handle, True)  # type: ignore[attr-defined]
            startup = subprocess.STARTUPINFO(lpAttributeList={"handle_list": handles})
            argv = [*args, f"--remote-debugging-io-pipes={handles[0]},{handles[1]}"]
            argv.append("about:blank")
            proc = subprocess.Popen(argv, startupinfo=startup, close_fds=True, stderr=subprocess.DEVNULL, creationflags=win_creationflags())
    except BaseException:
        os.close(parent_in)
        os.close(parent_out)
        raise
    finally:
        os.close(child_in)
        os.close(child_out)
    return proc, os.fdopen(parent_in, "rb", buffering=0), os.fdopen(parent_out, "wb", buffering=0)


def _frames(reader: IO[bytes]) -> Iterable[dict[str, Any]]:
    pending = bytearray()
    while chunk := reader.read(64 * 1024):
        for index, part in enumerate(chunk.split(b"\0")):
            if index:
                if pending:
                    msg = json.loads(pending)
                    if isinstance(msg, dict):
                        yield msg
                pending.clear()
            pending.extend(part)
            if len(pending) > _MAX_FRAME:
                raise ValueError("Browser control message exceeded the size limit.")


def _read_loop(state: dict[str, Any], reader: IO[bytes]) -> None:
    try:
        with reader:
            for msg in _frames(reader):
                with state["lock"]:
                    if reply := state["pending"].get(msg.get("id")):
                        reply.put_nowait(msg)
                    events = state["events"].get(msg.get("sessionId"))
                if events is not None:
                    if msg.get("method") == "Page.screencastFrame" and isinstance(params := msg.get("params"), dict):
                        send(state, "Page.screencastFrameAck", {"sessionId": params.get("sessionId")}, str(msg["sessionId"]), timeout=None)
                    with suppress(queue.Full):
                        events.put_nowait(msg)
    except (OSError, ValueError, queue.Full):
        pass
    finally:
        with state["lock"]:
            state["closed"].set()
            for reply in state["pending"].values():
                with suppress(queue.Full):
                    reply.put_nowait(None)


def open_channel(reader: IO[bytes], writer: IO[bytes]) -> dict[str, Any]:
    state = {
        "writer": writer, "lock": threading.Lock(), "writer_lock": threading.Lock(),
        "seq": itertools.count(1), "pending": {}, "events": {}, "targets": {},
        "attach_lock": threading.Lock(), "closed": threading.Event(),
    }
    threading.Thread(target=_read_loop, args=(state, reader), daemon=True, name="realm-browser-control").start()
    return state


def send(state: dict[str, Any], method: str, params: dict[str, object], session_id: str = "", *, timeout: float | None = 10.0) -> dict[str, object]:
    if state["closed"].is_set():
        raise ConnectionError("The browser control pipe is closed.")
    seq = next(state["seq"])
    msg: dict[str, object] = {"id": seq, "method": method, "params": params}
    if session_id:
        msg["sessionId"] = session_id
    data = json.dumps(msg).encode("utf-8") + b"\0"
    reply: queue.Queue[dict[str, Any] | None] = queue.Queue(1)
    if timeout is not None:
        with state["lock"]:
            state["pending"][seq] = reply
    try:
        with state["writer_lock"]:
            writer: IO[bytes] = state["writer"]
            offset = 0
            while offset < len(data):
                count = writer.write(data[offset:])
                if not count:
                    raise ConnectionError("The browser control pipe is closed.")
                offset += count
        if timeout is None:
            return {}
        response = reply.get(timeout=timeout)
    except queue.Empty as exc:
        raise TimeoutError("The browser did not respond.") from exc
    finally:
        if timeout is not None:
            with state["lock"]:
                state["pending"].pop(seq, None)
    if response is None:
        raise ConnectionError("The browser control pipe is closed.")
    if "error" in response:
        error = response["error"]
        raise RuntimeError(str(error.get("message") if isinstance(error, dict) else error))
    result = response.get("result")
    return result if isinstance(result, dict) else {}
