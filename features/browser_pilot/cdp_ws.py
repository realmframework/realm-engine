"""Zero-dependency pure-stdlib RFC 6455 WebSocket client & live screencast for loopback CDP."""

from __future__ import annotations

import base64
import json
import os
import socket
import struct
import threading
from collections.abc import Iterator
from contextlib import suppress
from urllib.parse import urlparse


def _recv_exact(sock: socket.socket, n: int) -> bytes:
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("CDP WebSocket closed unexpectedly.")
        buf.extend(chunk)
    return bytes(buf)


def _send_frame(sock: socket.socket, payload: bytes, opcode: int = 0x1) -> None:
    mask = os.urandom(4)
    length = len(payload)
    header = bytearray([0x80 | opcode])
    if length < 126:
        header.append(0x80 | length)
    elif length < 65536:
        header.append(0x80 | 126)
        header.extend(struct.pack("!H", length))
    else:
        header.append(0x80 | 127)
        header.extend(struct.pack("!Q", length))
    header.extend(mask)
    masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
    sock.sendall(bytes(header) + masked)


def _read_message(sock: socket.socket) -> str:
    fragments: list[bytes] = []
    while True:
        b1, b2 = _recv_exact(sock, 2)
        fin, opcode = bool(b1 & 0x80), b1 & 0x0F
        masked, length = bool(b2 & 0x80), b2 & 0x7F
        if length == 126:
            length = struct.unpack("!H", _recv_exact(sock, 2))[0]
        elif length == 127:
            length = struct.unpack("!Q", _recv_exact(sock, 8))[0]
        mask_key = _recv_exact(sock, 4) if masked else b""
        data = _recv_exact(sock, length) if length else b""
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
    path = parsed.path + (f"?{parsed.query}" if parsed.query else "")
    key = base64.b64encode(os.urandom(16)).decode("ascii")
    req = (
        f"GET {path} HTTP/1.1\r\nHost: {parsed.hostname}:{parsed.port}\r\n"
        f"Upgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {key}\r\n"
        "Sec-WebSocket-Version: 13\r\n\r\n"
    ).encode("ascii")
    sock = socket.create_connection((parsed.hostname, parsed.port), timeout=timeout)
    try:
        sock.settimeout(timeout)
        sock.sendall(req)
        hdr = bytearray()
        while b"\r\n\r\n" not in hdr:
            chunk = sock.recv(1024)
            if not chunk:
                raise ConnectionError("Incomplete CDP WebSocket handshake.")
            hdr.extend(chunk)
        if not hdr.startswith(b"HTTP/1.1 101"):
            raise ConnectionError("Browser rejected CDP WebSocket upgrade.")
        return sock
    except Exception:
        sock.close()
        raise


def cdp_send_batch(ws_url: str, commands: list[tuple[str, dict[str, object]]], timeout: float = 12.0) -> list[dict[str, object]]:
    """Send sequential CDP JSON-RPC commands over a loopback WebSocket connection."""
    results: list[dict[str, object]] = []
    with _open_cdp_socket(ws_url, timeout=timeout) as sock:
        for idx, (method, params) in enumerate(commands, start=1):
            _send_frame(sock, json.dumps({"id": idx, "method": method, "params": params}).encode("utf-8"))
            while True:
                msg = json.loads(_read_message(sock))
                if msg.get("id") == idx:
                    if "error" in msg:
                        err = msg["error"]
                        raise RuntimeError(str(err.get("message") if isinstance(err, dict) else err))
                    res = msg.get("result")
                    results.append(res if isinstance(res, dict) else {})
                    break
    return results


def cdp_screencast_iter(ws_url: str, max_w: int, max_h: int, stop_event: threading.Event) -> Iterator[dict[str, object]]:
    """Stream live Chrome CDP screencast frames & navigation updates until ``stop_event`` is set."""
    seq = 1
    with _open_cdp_socket(ws_url, timeout=6.0) as sock:
        sock.settimeout(0.45)
        for method, params in (
            ("Page.enable", {}),
            ("Page.startScreencast", {"format": "jpeg", "quality": 82, "maxWidth": max(320, min(3840, max_w)), "maxHeight": max(240, min(2400, max_h)), "everyNthFrame": 1}),
        ):
            _send_frame(sock, json.dumps({"id": seq, "method": method, "params": params}).encode("utf-8"))
            seq += 1
        try:
            while not stop_event.is_set():
                try:
                    raw = _read_message(sock)
                except TimeoutError:
                    continue
                except (ConnectionError, OSError):
                    break
                msg = json.loads(raw)
                method = msg.get("method")
                if method == "Page.screencastFrame" and isinstance(params := msg.get("params"), dict):
                    sid = params.get("sessionId")
                    if sid is not None:
                        seq += 1
                        with suppress(OSError):
                            _send_frame(sock, json.dumps({"id": seq, "method": "Page.screencastFrameAck", "params": {"sessionId": sid}}).encode("utf-8"))
                    raw_meta = params.get("metadata")
                    meta: dict[str, object] = raw_meta if isinstance(raw_meta, dict) else {}
                    yield {"type": "frame", "data": str(params.get("data") or ""), "w": meta.get("deviceWidth"), "h": meta.get("deviceHeight")}
                elif method in {"Page.frameNavigated", "Page.navigatedWithinDocument", "Page.loadEventFired"}:
                    yield {"type": "meta_dirty"}
        finally:
            with suppress(OSError):
                _send_frame(sock, json.dumps({"id": seq + 1, "method": "Page.stopScreencast", "params": {}}).encode("utf-8"))
