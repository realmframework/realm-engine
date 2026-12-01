"""Per-hop SSRF/Local-Only validator, DNS pinner, and manual redirect executor for API Lab."""

from __future__ import annotations

import socket
from collections.abc import Callable
from typing import Any
from urllib.parse import urljoin, urlparse, urlunsplit

import httpx

from core import secret_broker
from core.http_body import identity_headers, read_capped
from core.net_security import (
    is_blocked_metadata_host,
    is_loopback_ip,
    is_metadata_or_unsafe_ip,
    parse_ip,
)

MAX_REDIRECTS = 5
_REDIRECT_CODES = frozenset({301, 302, 303, 307, 308})


def _canonical_origin(scheme: str, host: str, port: int) -> str:
    default = 443 if scheme == "https" else 80
    net = f"[{host}]" if ":" in host else host
    return f"{scheme}://{net}" if port == default else f"{scheme}://{net}:{port}"


def validate_and_pin_api_url(
    raw_url: str,
    *,
    strict_local_only: bool,
    resolver: Callable[..., list[Any]] = socket.getaddrinfo,
    resolve_dns: bool = True,
) -> tuple[str, str, str, str]:
    """Validate one HTTP(S) hop under strict_local_only + metadata guards; return (pinned_url, host_hdr, sni, origin)."""
    url = (raw_url or "").strip()
    if not url or any(ord(c) < 32 or ord(c) == 127 for c in url):
        raise ValueError("Request URL must be a valid http:// or https:// URL.")
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username is not None or parsed.password is not None or "@" in parsed.netloc:
        raise ValueError("Request URL must start with http:// or https:// without embedded credentials.")
    try:
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
    except ValueError as exc:
        raise ValueError("Invalid URL port.") from exc
    if not (1 <= port <= 65535):
        raise ValueError("Invalid URL port.")
    host = parsed.hostname.lower().strip("[]").rstrip(".")
    literal = parse_ip(host)
    if strict_local_only:
        if host != "localhost" and (literal is None or not literal.is_loopback):
            raise PermissionError("Local-Only Lock is ON — only localhost / 127.0.0.1 / [::1] API targets are allowed until Cloud APIs are unlocked.")
    if is_blocked_metadata_host(host) or (literal is not None and is_metadata_or_unsafe_ip(literal)):
        raise ValueError("Cloud metadata, unspecified (0.0.0.0), link-local, or non-routable targets are blocked.")
    pinned_ip = str(literal) if literal is not None else ""
    if literal is None and (strict_local_only or resolve_dns):
        try:
            infos = resolver(host, port, type=socket.SOCK_STREAM)
        except OSError as exc:
            raise ValueError(f"Could not resolve hostname: {host}") from exc
        resolved = [str(info[4][0]) for info in infos]
        if not resolved:
            raise ValueError(f"Could not resolve hostname: {host}")
        for addr in resolved:
            parsed_addr = parse_ip(addr)
            if parsed_addr is None or is_metadata_or_unsafe_ip(parsed_addr):
                raise ValueError("URL resolves to a blocked metadata or non-routable IP address.")
            if strict_local_only and not is_loopback_ip(addr):
                raise PermissionError("Local-Only Lock is ON — hostname resolved to a non-loopback address.")
        pinned_ip = resolved[0]
    origin = _canonical_origin(parsed.scheme, host, port)
    if not pinned_ip:
        return url, parsed.netloc, host, origin
    ip_host = f"[{pinned_ip}]" if ":" in pinned_ip else pinned_ip
    pinned_netloc = f"{ip_host}:{parsed.port}" if parsed.port else ip_host
    pinned_url = urlunsplit((parsed.scheme, pinned_netloc, parsed.path or "/", parsed.query, ""))
    return pinned_url, parsed.netloc, host, origin


def _next_hop_headers(base: dict[str, str], host_hdr: str, *, pin_host: bool) -> httpx.Headers:
    out = identity_headers({k: v for k, v in base.items() if k.lower() != "host"})
    if pin_host:
        out["Host"] = host_hdr
    return out


def send_with_safe_redirects(
    method: str,
    url: str,
    headers: dict[str, str],
    params: dict[str, str],
    body: str,
    *,
    timeout_sec: float,
    strict_local_only: bool,
    transport: httpx.BaseTransport | None = None,
    resolver: Callable[..., list[Any]] = socket.getaddrinfo,
) -> tuple[httpx.Response, str]:
    """Execute an API Lab HTTP request with trust_env=False and per-hop redirect validation & DNS pinning."""
    cur_method, cur_url = method.upper(), url
    if secret_broker.contains_secret_placeholder(cur_url):
        raise PermissionError("Bound secret placeholders are not allowed inside the request URL; place them in headers, params, or body.")
    cur_headers, cur_params, raw_body = dict(headers), dict(params), body
    cur_body: bytes | None = raw_body.encode("utf-8") if raw_body and cur_method not in {"GET", "HEAD"} else None
    prev_origin, used_secrets = "", ()
    with httpx.Client(timeout=timeout_sec, follow_redirects=False, trust_env=False, transport=transport) as client:
        for hop in range(MAX_REDIRECTS + 1):
            pinned_url, host_hdr, sni_host, origin = validate_and_pin_api_url(
                cur_url, strict_local_only=strict_local_only, resolver=resolver, resolve_dns=(transport is None or strict_local_only),
            )
            if hop == 0:
                resolved, used_secrets = secret_broker.resolve_for_origin({"h": cur_headers, "p": cur_params, "b": raw_body}, origin)
                cur_headers, cur_params = dict(resolved["h"]), dict(resolved["p"])
                cur_body = str(resolved["b"]).encode("utf-8") if resolved["b"] and cur_method not in {"GET", "HEAD"} else None
            cross = bool(prev_origin and origin != prev_origin)
            if cross:
                if cur_method not in {"GET", "HEAD"} or cur_body is not None:
                    raise ValueError("A cross-origin redirect cannot replay an API Lab request body or action.")
                cur_headers.clear()
                client.cookies.clear()
            target_url = cur_url if transport is not None else pinned_url
            hop_hdrs = _next_hop_headers(cur_headers, host_hdr, pin_host=(transport is None and pinned_url != cur_url))
            ext = {"sni_hostname": sni_host} if target_url.startswith("https://") and target_url != cur_url and sni_host else {}
            with client.stream(cur_method, target_url, headers=hop_hdrs, params=cur_params or None, content=cur_body, extensions=ext) as resp:
                status = resp.status_code
                loc = resp.headers.get("location", "").strip() if status in _REDIRECT_CODES else ""
                if not loc:
                    content = read_capped(resp, 2 * 1024 * 1024)
                    if used_secrets:
                        content = secret_broker.redact_resolved(content.decode("utf-8", errors="replace"), used_secrets).encode("utf-8")
                    hdrs = {k: secret_broker.redact_resolved(v, used_secrets) for k, v in resp.headers.items()} if used_secrets else resp.headers
                    return httpx.Response(status, headers=hdrs, content=content, request=resp.request), cur_url
            if hop >= MAX_REDIRECTS:
                raise ValueError(f"Too many redirects (exceeded {MAX_REDIRECTS} hops).")
            cur_url = urljoin(cur_url, loc)
            prev_origin = origin
            cur_params = {}
            if status == 303 or (status in {301, 302} and cur_method == "POST"):
                if cur_method not in {"GET", "HEAD"}:
                    cur_method = "GET"
                cur_body = None
                cur_headers = {k: v for k, v in cur_headers.items() if k.lower() not in {"content-type", "content-length"}}
    raise ValueError(f"Too many redirects (exceeded {MAX_REDIRECTS} hops).")
