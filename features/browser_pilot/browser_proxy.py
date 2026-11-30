"""A bounded SOCKS5 CONNECT relay for isolated browser network traffic."""

from __future__ import annotations

import errno
import secrets
import select
import socket
import threading
import time
from collections.abc import Callable
from contextlib import suppress

from core.desktop_listener import reserve_listener
from features.browser_pilot.browser_network import connect_destination
from features.browser_pilot.socks_handshake import read_destination

Proxy = tuple[str, Callable[[], None], Callable[[Callable[[str], object]], None]]
_REPLY = b"\x05%s\x00\x01\x00\x00\x00\x00\x00\x00"
_TRANSIENT_ACCEPT_ERRNOS = frozenset({
    e for name in ("EINTR", "EAGAIN", "EWOULDBLOCK", "ECONNABORTED", "ECONNRESET", "ENFILE", "EMFILE")
    if (e := getattr(errno, name, None)) is not None
})

def _relay(client: socket.socket, upstream: socket.socket, stopping: threading.Event, can_continue: Callable[[], bool]) -> None:
    peers = {client: upstream, upstream: client}
    idle, next_check = 0, 0.0
    while peers and not stopping.is_set():
        if (now := time.monotonic()) >= next_check:
            if not can_continue():
                return
            next_check = now + 0.5
        readable = select.select(list(peers), [], [], 0.5)[0]
        idle = 0 if readable else idle + 1
        if idle >= 240:
            return
        for conn in readable:
            target = peers[conn]
            if data := conn.recv(64 * 1024):
                target.sendall(data)
            else:
                with suppress(OSError):
                    target.shutdown(socket.SHUT_WR)
                del peers[conn]

def start_proxy(is_local_only: Callable[[], bool], dev: tuple[str, int] | None = None) -> Proxy:
    listener = reserve_listener()
    try:
        listener.listen(32)
        listener.settimeout(0.5)
    except BaseException:
        listener.close()
        raise
    stop = threading.Event()
    active_clients = threading.BoundedSemaphore(64)
    listener_port = int(listener.getsockname()[1])
    address = f"socks5://127.0.0.1:{listener_port}"
    marker = f"{secrets.token_hex(12)}.invalid"
    observed = threading.Event()
    expected: tuple[str, int] | None = None

    def handle(client: socket.socket) -> None:
        try:
            with client:
                client.settimeout(4.0)
                try:
                    host, port = read_destination(client)
                    if (host, port) == expected:
                        observed.set()
                        raise PermissionError("Browser proxy readiness probe completed.")
                    if stop.is_set():
                        return
                    upstream = connect_destination(host, port, dev, is_local_only)
                except (OSError, ValueError):
                    with suppress(OSError):
                        client.sendall(_REPLY % b"\x02")
                    return
                with upstream:
                    client.settimeout(4.0)
                    client.sendall(_REPLY % b"\x00")
                    _relay(client, upstream, stop, lambda: dev is not None or not is_local_only())
        except OSError:
            pass
        finally:
            active_clients.release()

    def accept() -> None:
        while not stop.is_set():
            try:
                client, _ = listener.accept()
            except TimeoutError:
                continue
            except OSError as exc:
                if stop.is_set():
                    return
                if exc.errno in _TRANSIENT_ACCEPT_ERRNOS:
                    time.sleep(0.02)
                    continue
                return
            if not active_clients.acquire(blocking=False):
                client.close()
                continue
            worker = threading.Thread(target=handle, args=(client,), name="realm-browser-connection", daemon=True)
            try:
                worker.start()
            except RuntimeError:
                client.close()
                active_clients.release()

    threading.Thread(target=accept, name="realm-browser-egress", daemon=True).start()

    def close() -> None:
        stop.set()
        listener.close()

    def verify(navigate: Callable[[str], object]) -> None:
        nonlocal expected
        probes = (("http", marker, 80), ("https", marker, 443), ("http", "127.0.0.1", listener_port))
        try:
            for scheme, host, port in probes:
                observed.clear()
                expected = (host, port)
                navigate(f"{scheme}://{host}:{port}/")
                if not observed.wait(1.0):
                    raise RuntimeError("The browser did not use REALM's required network proxy.")
        finally:
            expected = None

    return address, close, verify
