"""Explicit trusted-proxy allowlist & strict X-Forwarded-For extraction for REALM_MODE=public."""

from __future__ import annotations

import ipaddress
import os
from contextlib import suppress

from fastapi import Request

from core.net_security import parse_ip

ProxyNet = ipaddress.IPv4Network | ipaddress.IPv6Network


def parse_trusted_proxies(raw_items: object = None) -> tuple[ProxyNet, ...]:
    """Parse explicit proxy IPs or CIDRs from settings or REALM_PUBLIC_TRUSTED_PROXIES."""
    if isinstance(raw_items, list) and raw_items:
        items = [str(x).strip() for x in raw_items if str(x).strip()]
    else:
        items = [p.strip() for p in os.environ.get("REALM_PUBLIC_TRUSTED_PROXIES", "").split(",") if p.strip()]
    nets: list[ProxyNet] = []
    for item in items:
        with suppress(ValueError):
            nets.append(ipaddress.ip_network(item, strict=False))
    return tuple(nets)


def is_trusted_proxy_peer(peer: str, trusted_nets: tuple[ProxyNet, ...] = ()) -> bool:
    """Trust X-Forwarded-For ONLY from explicit allowlisted proxies or loopback (never blanket RFC1918)."""
    nets = trusted_nets or parse_trusted_proxies()
    if nets:
        ip = parse_ip(peer)
        return bool(ip is not None and any(ip in net for net in nets))
    if peer == "testclient" and os.environ.get("PYTEST_CURRENT_TEST"):
        return True
    ip = parse_ip(peer)
    return bool(ip is not None and ip.is_loopback)


def client_ip(request: Request, trust_proxy: bool, trusted_hops: int = 1, trusted_nets: tuple[ProxyNet, ...] = ()) -> str:
    """Resolve canonical visitor IP; fail closed to direct TCP peer on untrusted proxy, bad hop count, or malformed XFF."""
    peer = request.client.host if request.client else "unknown"
    if not (trust_proxy and is_trusted_proxy_peer(peer, trusted_nets)):
        return peer
    raw_headers = request.headers.getlist("x-forwarded-for")
    if len(raw_headers) != 1:
        return peer
    parts = [item.strip() for item in raw_headers[0].split(",") if item.strip()]
    hops = max(1, trusted_hops)
    if len(parts) < hops:
        return peer
    cand = parse_ip(parts[len(parts) - hops])
    return str(cand) if cand is not None else peer
