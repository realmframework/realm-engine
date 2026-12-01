"""Opt-in Private Mobile / Tailscale Companion guard: strict route allowlist, HTTPS transport & session expiry."""

from __future__ import annotations

import json
import os
from contextlib import suppress
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from starlette.types import Scope

from core import companion_tokens as ct
from core import companion_transport as tr
from core import policy, qr_svg
from core.net_security import parse_ip
from core.runtime import data_root

COOKIE_NAME = ct.COOKIE_NAME
DEFAULT_SESSION_TTL_SECONDS = ct.DEFAULT_SESSION_TTL_SECONDS
load_or_create_secrets = ct.load_or_create_secrets
rotate_secrets = ct.rotate_secrets
sign_session_cookie = ct.sign_session_cookie
verify_session_cookie = ct.verify_session_cookie
revoke_session_cookie = ct.revoke_session_cookie
verify_pairing_token = ct.verify_pairing_token
session_ttl_seconds = ct.session_ttl_seconds
tls_cert_key_paths = tr.tls_cert_key_paths
configured_public_url = tr.configured_public_url
companion_port = tr.companion_port
is_private_lan_or_tailscale_ip = tr.is_private_lan_or_tailscale_ip
detect_lan_ip = tr.detect_lan_ip
is_secure_transport = tr.is_secure_transport
companion_only_asgi = tr.companion_only_asgi
start_companion_tls_listener = tr.start_companion_tls_listener
stop_companion_listener = tr.stop_companion_listener

_MUTATING_METHODS = frozenset({"POST", "PUT", "DELETE", "PATCH"})
_OPEN_ROUTES = frozenset({
    ("GET", "/companion"), ("GET", "/companion/manifest.webmanifest"),
    ("GET", "/favicon.ico"), ("GET", "/healthz"),
    ("POST", "/api/companion/pair"), ("POST", "/api/companion/logout"),
})
_OPEN_STATIC = frozenset({"/static/logo-192.png", "/static/logo-512.png", "/static/favicon-32.png", "/static/favicon-16.png"})
COMPANION_API_ROUTES = frozenset({
    ("GET", "/api/memory"), ("POST", "/api/channels/capture"),
    ("GET", "/api/search"), ("GET", "/api/social"),
})

def is_companion_enabled(root: Path | None = None) -> bool:
    """Return True ONLY when user explicitly opted in and organization policy allows it."""
    base = root or data_root()
    pol = policy.load_admin_policy(base)
    if pol.active and pol.enforce_local_only:
        return False
    cfg_p = base / "workspace.json"
    if not cfg_p.is_file() or cfg_p.is_symlink():
        return False
    try:
        raw = json.loads(cfg_p.read_text(encoding="utf-8"))
        return bool(raw.get("mobile_companion_enabled", False)) if isinstance(raw, dict) else False
    except (OSError, ValueError):
        return False

def is_companion_route_allowed(method: str, path: str, query_string: bytes = b"") -> tuple[str, str]:
    """Default-deny method-aware allowlist for Mobile Companion endpoints."""
    pair = (method.upper(), path)
    if pair in _OPEN_ROUTES or (method.upper() == "GET" and path in _OPEN_STATIC):
        return "open", ""
    if pair not in COMPANION_API_ROUTES:
        return "denied", "Endpoint is not permitted for Mobile Companion sessions."
    if pair == ("GET", "/api/search"):
        qs = parse_qs(query_string.decode("latin-1", errors="ignore"), keep_blank_values=False)
        for flag in ("ask_tutor", "use_web_search"):
            if any(v.strip().lower() not in {"0", "false", "f", "off", "no", "n"} for v in qs.get(flag, [])):
                return "denied", "Companion vault search is read-only (tutor & web search disabled)."
        for prov in qs.get("provider", []):
            if prov.strip().lower() not in {"", "ollama", "builtin"}:
                return "denied", "Companion vault search allows local retrieval only."
    return "api", ""


def build_companion_status(root: Path, port: int = 8000) -> dict[str, object]:
    enabled, tok, lan_ip = is_companion_enabled(root), load_or_create_secrets(root)["pairing_token"], detect_lan_ip()
    pub, tls = configured_public_url(), tls_cert_key_paths()
    if pub:
        base_url, mode, tls_ok = f"{pub}/companion", "https_proxy", True
    elif tls is not None:
        base_url, mode, tls_ok = f"https://{lan_ip}:{companion_port(port)}/companion", "https_direct", True
    else:
        base_url, mode, tls_ok = f"http://127.0.0.1:{port}/companion", "loopback_only", False
    pair_url = f"{base_url}#pair={tok}" if (enabled and tls_ok) else ""
    notice = "" if tls_ok else (
        "HTTPS required for remote phones. Desktop stays strictly on 127.0.0.1 until you configure "
        "Tailscale Serve (REALM_COMPANION_PUBLIC_URL=https://...) or TLS certificates (REALM_COMPANION_TLS_CERT & REALM_COMPANION_TLS_KEY)."
    )
    return {
        "enabled": enabled, "lan_ip": lan_ip, "companion_url": base_url, "pairing_url": pair_url,
        "pairing_token": tok if enabled else "", "tls_configured": tls_ok, "transport_mode": mode, "tls_notice": notice,
        "session_ttl_seconds": session_ttl_seconds(),
        "token_hint": f"{tok[:4]}••••{tok[-4:]}" if len(tok) >= 8 else "••••",
        "qr_svg": qr_svg.render_qr_svg(pair_url) if pair_url else "",
    }


def validate_companion_request(scope: Scope, headers: dict[bytes, bytes], host_name: str, raw_host: str, *, peer_ip: str = "") -> tuple[int, str] | None:
    """Enforce opt-in state, private/proxy peer, HTTPS transport, method/path allowlist, CSRF, and v2 cookie expiry."""
    root = data_root()
    if not is_companion_enabled(root):
        return 403, "Invalid Host header for local server."
    is_test = bool(peer_ip == "testclient" and os.environ.get("PYTEST_CURRENT_TEST"))
    if not peer_ip or (not is_test and parse_ip(peer_ip) is None):
        return 403, "Missing or invalid peer address for Mobile Companion."
    if not is_test and not tr.host_allowed_for_companion(host_name, peer_ip):
        return 403, "Mobile Companion allows private LAN, Tailscale, or configured HTTPS proxy peers only."
    if is_test and host_name not in {(urlparse(configured_public_url()).hostname or "").lower()} and (host_name in {"127.0.0.1", "localhost", "::1", "testserver"} or not is_private_lan_or_tailscale_ip(host_name)):
        return 403, "Mobile Companion allows private LAN or Tailscale hosts only."
    if not is_secure_transport(scope, headers, peer_ip):
        return 403, "Mobile Companion requires HTTPS (TLS) outside loopback."
    path, method = str(scope.get("path", "")), str(scope.get("method", "GET")).upper()
    tier, reason = is_companion_route_allowed(method, path, bytes(scope.get("query_string", b"")))
    if tier == "denied":
        return 403, reason
    sec_fetch = headers.get(b"sec-fetch-site", b"").decode("latin-1").strip().lower()
    if sec_fetch == "cross-site" and (method in _MUTATING_METHODS or path.startswith("/api/")):
        return 403, "Cross-site Companion requests are blocked."
    if method in _MUTATING_METHODS:
        if sec_fetch and sec_fetch not in {"same-origin", "none"}:
            return 403, "Cross-origin Companion mutation blocked."
        for hdr_key in (b"origin", b"referer"):
            if raw_val := headers.get(hdr_key, b"").decode("latin-1").strip():
                p = urlparse(raw_val)
                if raw_val.lower() == "null" or p.scheme != "https" or p.netloc.lower() != raw_host:
                    return 403, "Cross-origin or non-HTTPS Companion mutation blocked."
                break
        if path.startswith("/api/"):
            ctype = headers.get(b"content-type", b"").decode("latin-1").split(";", 1)[0].strip().lower()
            if ctype and ctype != "application/json":
                return 415, "Unsupported Content-Type for Companion API request."
    if tier == "open":
        scope["realm_companion_request"] = True
        return None
    jar = SimpleCookie()
    with suppress(Exception):
        jar.load(headers.get(b"cookie", b"").decode("latin-1"))
    if COOKIE_NAME in jar and verify_session_cookie(root, jar[COOKIE_NAME].value):
        scope["realm_companion_request"] = True
        return None
    return 401, "Companion device pairing required."
