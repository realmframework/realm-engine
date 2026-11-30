"""Companion TLS/proxy transport helpers, private LAN/Tailscale IP checks, and dedicated HTTPS listener."""

from __future__ import annotations

import ipaddress
import os
import socket
import threading
from collections.abc import Callable
from contextlib import suppress
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from starlette.types import ASGIApp, Receive, Scope, Send

from core.desktop_listener import reserve_listener
from core.net_security import is_loopback_ip, parse_ip

_LAN_V4_NETS = (ipaddress.ip_network("10.0.0.0/8"), ipaddress.ip_network("172.16.0.0/12"), ipaddress.ip_network("192.168.0.0/16"), ipaddress.ip_network("100.64.0.0/10"))
_LAN_V6_NETS = (ipaddress.ip_network("fc00::/7"), ipaddress.ip_network("fe80::/10"))


def is_private_lan_or_tailscale_ip(host: str) -> bool:
    """Allow strictly loopback, RFC 1918 LAN, or Tailscale CGNAT (100.64.0.0/10) peers."""
    clean = (host or "").strip("[]").lower()
    if clean in {"localhost", "127.0.0.1", "::1"}:
        return True
    ip = parse_ip(clean)
    return bool(ip and (ip.is_loopback or any(ip in n for n in (_LAN_V4_NETS if isinstance(ip, ipaddress.IPv4Address) else _LAN_V6_NETS))))
def detect_lan_ip() -> str:
    """Return the host's primary private LAN/Tailscale IPv4 address (zero outbound packets)."""
    for probe in ("100.64.0.1", "192.0.2.1"):
        with suppress(OSError):
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect((probe, 80))
                cand = str(s.getsockname()[0])
                if cand and cand != "127.0.0.1" and is_private_lan_or_tailscale_ip(cand):
                    return cand
    return "127.0.0.1"
def tls_cert_key_paths() -> tuple[Path, Path] | None:
    cert_raw, key_raw = os.environ.get("REALM_COMPANION_TLS_CERT", "").strip(), os.environ.get("REALM_COMPANION_TLS_KEY", "").strip()
    if not cert_raw or not key_raw:
        return None
    cert, key = Path(cert_raw).expanduser(), Path(key_raw).expanduser()
    return (cert.resolve(), key.resolve()) if not (cert.is_symlink() or key.is_symlink()) and cert.is_file() and key.is_file() else None
def configured_public_url() -> str:
    """Return a validated https:// origin from REALM_COMPANION_PUBLIC_URL (e.g. Tailscale Serve)."""
    raw = os.environ.get("REALM_COMPANION_PUBLIC_URL", "").strip().rstrip("/")
    if not raw or any(ord(c) < 32 or ord(c) == 127 for c in raw):
        return ""
    parsed = urlparse(raw)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        return ""
    try:
        port = parsed.port
    except ValueError:
        return ""
    host = parsed.hostname.lower().strip("[]").rstrip(".")
    if (port is not None and not (1 <= port <= 65535)) or not host or host == "localhost" or is_loopback_ip(host):
        return ""
    netloc = f"[{host}]" if ":" in host else host
    return f"https://{netloc}:{port}" if port and port != 443 else f"https://{netloc}"
def trusted_companion_proxies() -> tuple[ipaddress.IPv4Network | ipaddress.IPv6Network, ...]:
    nets: list[ipaddress.IPv4Network | ipaddress.IPv6Network] = []
    for item in os.environ.get("REALM_COMPANION_TRUSTED_PROXIES", "").split(","):
        if clean := item.strip():
            with suppress(ValueError):
                nets.append(ipaddress.ip_network(clean, strict=False))
    return tuple(nets)
def peer_is_trusted_proxy(peer_ip: str) -> bool:
    ip = parse_ip(peer_ip)
    if ip is None:
        return False
    return any(ip in net for net in nets) if (nets := trusted_companion_proxies()) else (bool(configured_public_url()) and ip.is_loopback)
def companion_port(default_admin_port: int = 8000) -> int:
    if raw := os.environ.get("REALM_COMPANION_PORT", "").strip():
        with suppress(ValueError):
            if 1 <= (val := int(raw)) <= 65535:
                return val
    return default_admin_port + 1 if default_admin_port < 65535 else 8443
def is_secure_transport(scope: Scope, headers: dict[bytes, bytes], peer_ip: str = "") -> bool:
    """Return True when served over direct TLS (https) or an explicitly trusted HTTPS reverse proxy."""
    if str(scope.get("scheme", "http")).lower() == "https":
        return True
    return headers.get(b"x-forwarded-proto", b"").decode("latin-1").strip().lower() == "https" and peer_is_trusted_proxy(peer_ip)
def host_allowed_for_companion(host_name: str, peer_ip: str) -> bool:
    pub = configured_public_url()
    pub_host = (urlparse(pub).hostname or "").strip("[]").lower() if pub else ""
    if pub_host and host_name == pub_host and peer_is_trusted_proxy(peer_ip):
        return True
    if host_name in {"127.0.0.1", "localhost", "::1", "testserver"}:
        return False
    return is_private_lan_or_tailscale_ip(host_name) and is_private_lan_or_tailscale_ip(peer_ip)


def companion_only_asgi(app: ASGIApp) -> ASGIApp:
    """Wrap an ASGI app on a dedicated Companion listener so requests can never reach local-admin mode."""
    async def _wrapped(scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "websocket":
            await send({"type": "websocket.close", "code": 1008})
            return
        if scope["type"] == "http":
            scope = {**scope, "realm_companion_listener": True}
        await app(scope, receive, send)
    return _wrapped

def start_companion_tls_listener(asgi_app: Any, admin_port: int, _find_port: Callable[[int, str], int], *, enabled: bool) -> tuple[Any, threading.Thread] | None:
    """Start a dedicated HTTPS-only Companion listener when opted in and TLS cert/key are configured."""
    if not enabled or (tls := tls_cert_key_paths()) is None:
        return None
    import uvicorn
    c_host = detect_lan_ip()
    listener = reserve_listener(companion_port(admin_port), c_host)
    c_port = int(listener.getsockname()[1])
    srv = uvicorn.Server(uvicorn.Config(companion_only_asgi(asgi_app), host=c_host, port=c_port, ssl_certfile=str(tls[0]), ssl_keyfile=str(tls[1]), log_config=None, timeout_graceful_shutdown=3, lifespan="off", proxy_headers=False, access_log=False))
    def _serve() -> None:
        try:
            srv.run(sockets=[listener.dup()])
        finally:
            listener.close()
    th = threading.Thread(target=_serve, name="realm-companion-https", daemon=True)
    try:
        th.start()
    except BaseException:
        listener.close()
        raise
    return srv, th

def stop_companion_listener(cmp_pair: tuple[Any, threading.Thread] | None, *, join: bool = False) -> None:
    if cmp_pair is not None:
        cmp_pair[0].should_exit = True
        if join:
            cmp_pair[1].join(timeout=5)
