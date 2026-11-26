"""Read only the small, bounded SOCKS5 TCP handshake used by Chromium."""

import socket
import time
from ipaddress import ip_address

from core.net_security import parse_ip


def _receive(conn: socket.socket, amount: int, deadline: float) -> bytes:
    data = bytearray()
    while len(data) < amount:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("Browser proxy handshake timed out.")
        conn.settimeout(remaining)
        chunk = conn.recv(amount - len(data))
        if not chunk:
            raise ConnectionError("Incomplete browser proxy handshake.")
        data.extend(chunk)
    return bytes(data)

def read_destination(client: socket.socket) -> tuple[str, int]:
    deadline = time.monotonic() + 4

    def read(amount: int) -> bytes:
        return _receive(client, amount, deadline)

    version, count = read(2)
    if version != 5 or 0 not in read(count):
        raise ValueError("Unsupported browser proxy handshake.")
    client.sendall(b"\x05\x00")
    version, command, reserved, address_type = read(4)
    if (version, command, reserved) != (5, 1, 0):
        raise ValueError("Only browser TCP connections are supported.")
    if address_type == 3:
        host = read(read(1)[0]).decode("ascii")
        if address := parse_ip(host):
            host = str(address)
        elif not host or len(host) > 253 or any(not (char.isalnum() or char in "-._") for char in host):
            raise ValueError("Invalid browser destination.")
    elif address_type in (1, 4):
        host = str(ip_address(read(4 if address_type == 1 else 16)))
    else:
        raise ValueError("Unsupported browser address type.")
    return host, int.from_bytes(read(2), "big")
