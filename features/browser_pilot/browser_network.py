"""Resolve browser proxy destinations and connect only to checked numeric addresses."""

from __future__ import annotations

import socket
from collections.abc import Callable
from contextlib import suppress
from urllib.parse import urlsplit

from core.net_security import is_public_ip, parse_ip

PUBLIC_PORTS = frozenset({80, 443, 8080, 8443})


def development_destination(url: str) -> tuple[str, int] | None:
    parsed = urlsplit(url)
    host = (parsed.hostname or "").casefold().rstrip(".")
    address = parse_ip(host)
    if host != "localhost" and not (address and address.is_loopback):
        return None
    return str(address) if address is not None else host, parsed.port or (443 if parsed.scheme == "https" else 80)


def allowed_addresses(host: str, port: int, dev: tuple[str, int] | None, public_allowed: bool) -> list[str]:
    host = host.casefold().rstrip(".")
    if dev is not None:
        if (host, port) != dev:
            return []
        if host != "localhost" and not ((ip := parse_ip(host)) and ip.is_loopback):
            return []
        return ["127.0.0.1", "::1"] if host == "localhost" else [host]
    if not public_allowed or port not in PUBLIC_PORTS or not host or host == "localhost" or host.endswith((".local", ".internal")):
        return []
    literal = parse_ip(host)
    addresses = [str(literal)] if literal else list(dict.fromkeys(str(item[4][0]) for item in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)))
    return addresses if addresses and all(is_public_ip(address) for address in addresses) else []


def connect_destination(host: str, port: int, dev: tuple[str, int] | None, is_local_only: Callable[[], bool]) -> socket.socket:
    for address in allowed_addresses(host, port, dev, not is_local_only()):
        remote = socket.socket(socket.AF_INET6 if ":" in address else socket.AF_INET, socket.SOCK_STREAM)
        remote.settimeout(4.0)
        try:
            if dev is None and is_local_only():
                remote.close()
                break
            remote.connect((address, port))  # Numeric addresses preserve the checked DNS answer.
            return remote
        except OSError:
            with suppress(OSError):
                remote.close()
    raise PermissionError("Browser destination denied or unavailable.")
