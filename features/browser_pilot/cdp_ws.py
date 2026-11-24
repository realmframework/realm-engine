"""Zero-dependency pure-stdlib RFC 6455 WebSocket client, pipelined CDP input & live screencast."""

from __future__ import annotations

import base64
import json
import os
import select
import socket
import struct
import threading
from collections.abc import Callable, Iterator
from contextlib import suppress
from urllib.parse import urlparse

_POOL_LOCK, _POOL = threading.Lock(), {}  # type: ignore[var-annotated]
def _recv_exact(sock: socket.socket, n: int) -> bytes:
    buf = bytearray()
    while len(buf) < n:
        if not (chunk := sock.recv(n - len(buf))):
            raise ConnectionError("CDP WebSocket closed unexpectedly.")
        buf.extend(chunk)
    return bytes(buf)

def _send_frame(sock: socket.socket, payload: bytes, opcode: int = 0x1) -> None:
    mask, n = os.urandom(4), len(payload)
    ext = bytes([0x80 | n]) if n < 126 else (bytes([0x80 | 126]) + struct.pack("!H", n) if n < 65536 else bytes([0x80 | 127]) + struct.pack("!Q", n))
    sock.sendall(bytes([0x80 | opcode]) + ext + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))

def _read_message(sock: socket.socket) -> str:
    fragments: list[bytes] = []
    while True:
        b1, b2 = _recv_exact(sock, 2)
        fin, opcode, masked, length = bool(b1 & 0x80), b1 & 0x0F, bool(b2 & 0x80), b2 & 0x7F
        length = struct.unpack("!H", _recv_exact(sock, 2))[0] if length == 126 else (struct.unpack("!Q", _recv_exact(sock, 8))[0] if length == 127 else length)
        mask_key, data = (_recv_exact(sock, 4) if masked else b""), (_recv_exact(sock, length) if length else b"")
        if masked:
            data = bytes(b ^ mask_key[i % 4] for i, b in enumerate(data))
        if opcode == 0x8:
            raise ConnectionError("CDP WebSocket closed by browser.")
        if opcode == 0x9:
            _send_frame(sock, data, opcode=0xA)
            continue
        if opcode in {0x0, 0x1, 0x2}:
            fragments.append(data)
            if fin:
                return b"".join(fragments).decode("utf-8", errors="replace")

def _open_cdp_socket(ws_url: str, timeout: float) -> socket.socket:
    parsed = urlparse(ws_url)
    if parsed.scheme != "ws" or parsed.hostname not in {"127.0.0.1", "localhost"} or not parsed.port:
        raise ValueError("CDP WebSocket must target loopback ws://127.0.0.1:<port>.")
    path, key = parsed.path + (f"?{parsed.query}" if parsed.query else ""), base64.b64encode(os.urandom(16)).decode("ascii")
    req = f"GET {path} HTTP/1.1\r\nHost: {parsed.hostname}:{parsed.port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n".encode("ascii")
    sock = socket.create_connection((parsed.hostname, parsed.port), timeout=timeout)
    try:
        sock.settimeout(timeout)
        sock.sendall(req)
        hdr = bytearray()
        while b"\r\n\r\n" not in hdr:
            if not (chunk := sock.recv(1024)):
                raise ConnectionError("Incomplete CDP WebSocket handshake.")
            hdr.extend(chunk)
        if not hdr.startswith(b"HTTP/1.1 101"):
            raise ConnectionError("Browser rejected CDP WebSocket upgrade.")
        return sock
    except Exception:
        sock.close()
        raise

def close_cached_sockets() -> None:
    """Close any persistent loopback CDP control sockets (called when browser session ends)."""
    with _POOL_LOCK:
        for sock, _ in _POOL.values():
            with suppress(OSError):
                sock.close()
        _POOL.clear()

def _with_pooled[T](ws_url: str, timeout: float, fn: Callable[[socket.socket, int], tuple[T, int]]) -> T:
    with _POOL_LOCK:
        for attempt in range(2):
            sock, seq = _POOL[ws_url] if ws_url in _POOL else (_open_cdp_socket(ws_url, timeout=timeout), 0)
            try:
                sock.settimeout(timeout)
                out, next_seq = fn(sock, seq)
                _POOL[ws_url] = (sock, next_seq)
                return out
            except (ConnectionError, OSError):
                _POOL.pop(ws_url, None)
                with suppress(OSError):
                    sock.close()
                if attempt == 1:
                    raise
    raise ConnectionError("CDP WebSocket retry exhausted.")

def cdp_send_batch(ws_url: str, commands: list[tuple[str, dict[str, object]]], timeout: float = 12.0) -> list[dict[str, object]]:
    """Send sequential CDP JSON-RPC commands reusing a persistent loopback socket with auto-reconnect."""
    def _run(sock: socket.socket, seq: int) -> tuple[list[dict[str, object]], int]:
        results: list[dict[str, object]] = []
        for method, params in commands:
            seq += 1
            _send_frame(sock, json.dumps({"id": seq, "method": method, "params": params}).encode("utf-8"))
            while (msg := json.loads(_read_message(sock))).get("id") != seq:
                continue
            if "error" in msg:
                err = msg["error"]
                raise RuntimeError(str(err.get("message") if isinstance(err, dict) else err))
            results.append(res if isinstance((res := msg.get("result")), dict) else {})
        return results, seq
    return _with_pooled(ws_url, timeout, _run)

def cdp_send_nowait(ws_url: str, method: str, params: dict[str, object], timeout: float = 6.0) -> None:
    """Pipeline a fire-and-forget CDP event (e.g. mouseWheel) on the persistent socket, draining completed acks."""
    def _run(sock: socket.socket, seq: int) -> tuple[None, int]:
        while select.select([sock], [], [], 0)[0]:
            _read_message(sock)
        _send_frame(sock, json.dumps({"id": seq + 1, "method": method, "params": params}).encode("utf-8"))
        return None, seq + 1
    _with_pooled(ws_url, timeout, _run)

def cdp_screencast_iter(ws_url: str, max_w: int, max_h: int, stop_event: threading.Event) -> Iterator[dict[str, object]]:
    """Stream live Chrome CDP screencast frames & navigation updates until ``stop_event`` is set."""
    seq, cfg = 1, {"format": "jpeg", "quality": 70, "maxWidth": max(320, min(1920, max_w)), "maxHeight": max(240, min(1440, max_h)), "everyNthFrame": 1}
    with _open_cdp_socket(ws_url, timeout=6.0) as sock:
        sock.settimeout(0.45)
        for method, params in (("Page.enable", {}), ("Page.startScreencast", cfg)):
            _send_frame(sock, json.dumps({"id": seq, "method": method, "params": params}).encode("utf-8"))
            seq += 1
        try:
            while not stop_event.is_set():
                try:
                    msg = json.loads(_read_message(sock))
                except TimeoutError:
                    continue
                except (ConnectionError, OSError):
                    break
                method = msg.get("method")
                if method == "Page.screencastFrame" and isinstance(params := msg.get("params"), dict):
                    if (sid := params.get("sessionId")) is not None:
                        seq += 1
                        with suppress(OSError):
                            _send_frame(sock, json.dumps({"id": seq, "method": "Page.screencastFrameAck", "params": {"sessionId": sid}}).encode("utf-8"))
                    meta = raw_meta if isinstance((raw_meta := params.get("metadata")), dict) else {}
                    yield {"type": "frame", "data": str(params.get("data") or ""), "w": meta.get("deviceWidth"), "h": meta.get("deviceHeight")}
                elif method in {"Page.frameNavigated", "Page.navigatedWithinDocument", "Page.loadEventFired"}:
                    yield {"type": "meta_dirty"}
        finally:
            with suppress(OSError):
                _send_frame(sock, json.dumps({"id": seq + 1, "method": "Page.stopScreencast", "params": {}}).encode("utf-8"))
