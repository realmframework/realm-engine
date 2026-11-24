"""Opt-in Private Mobile / LAN / Tailscale Companion authentication & security guard (OFF by default)."""

from __future__ import annotations

import hashlib
import hmac
import ipaddress
import json
import os
import secrets
import socket
from contextlib import suppress
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import urlparse

from starlette.types import Scope

from core import policy, qr_svg
from core.db import atomic_write_text
from core.runtime import data_root

COOKIE_NAME = "realm_companion"
_SECRETS_FILE = ".companion_secrets.json"
_LAN_V4_NETS = (ipaddress.ip_network("10.0.0.0/8"), ipaddress.ip_network("172.16.0.0/12"), ipaddress.ip_network("192.168.0.0/16"), ipaddress.ip_network("100.64.0.0/10"))
_LAN_V6_NETS = (ipaddress.ip_network("fc00::/7"), ipaddress.ip_network("fe80::/10"))
_OPEN_PATHS = frozenset({"/companion", "/companion/manifest.webmanifest", "/api/companion/pair", "/favicon.ico", "/healthz"})

def is_private_lan_or_tailscale_ip(host: str) -> bool:
    """Allow strictly loopback, RFC 1918 LAN, or Tailscale CGNAT (100.64.0.0/10) peers."""
    clean = (host or "").strip("[]").lower()
    if clean in {"localhost", "127.0.0.1", "::1"}:
        return True
    try:
        ip = ipaddress.ip_address(clean)
    except ValueError:
        return False
    return ip.is_loopback or (any(ip in n for n in _LAN_V4_NETS) if isinstance(ip, ipaddress.IPv4Address) else any(ip in n for n in _LAN_V6_NETS))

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

def _secrets_path(root: Path) -> Path:
    p = root / _SECRETS_FILE
    if p.is_symlink():
        raise ValueError("Companion secrets file cannot be a symbolic link.")
    return p

def load_or_create_secrets(root: Path) -> dict[str, str]:
    p = _secrets_path(root)
    if p.is_file():
        with suppress(OSError, ValueError):
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("pairing_token") and data.get("cookie_secret"):
                return {"pairing_token": str(data["pairing_token"]), "cookie_secret": str(data["cookie_secret"])}
    return rotate_secrets(root)

def rotate_secrets(root: Path) -> dict[str, str]:
    p = _secrets_path(root)
    fresh = {"pairing_token": secrets.token_urlsafe(18), "cookie_secret": secrets.token_urlsafe(32)}
    p.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_text(p, json.dumps(fresh, indent=2))
    if os.name != "nt":
        with suppress(OSError):
            os.chmod(p, 0o600)
    return fresh

def sign_session_cookie(root: Path) -> str:
    sec, nonce = load_or_create_secrets(root)["cookie_secret"].encode("utf-8"), secrets.token_urlsafe(12)
    return f"{nonce}.{hmac.new(sec, nonce.encode('utf-8'), hashlib.sha256).hexdigest()[:32]}"

def verify_session_cookie(root: Path, raw_value: str) -> bool:
    if "." not in (raw_value or ""):
        return False
    nonce, sig = raw_value.split(".", 1)
    sec = load_or_create_secrets(root)["cookie_secret"].encode("utf-8")
    expected = hmac.new(sec, nonce.encode("utf-8"), hashlib.sha256).hexdigest()[:32]
    return bool(nonce) and hmac.compare_digest(sig, expected)

def verify_pairing_token(root: Path, token: str) -> bool:
    clean = (token or "").strip()
    return bool(clean) and hmac.compare_digest(clean, load_or_create_secrets(root)["pairing_token"])

def build_companion_status(root: Path, port: int = 8000) -> dict[str, object]:
    enabled, tok, lan_ip = is_companion_enabled(root), load_or_create_secrets(root)["pairing_token"], detect_lan_ip()
    base_url = f"http://{lan_ip}:{port}/companion"
    pair_url = f"{base_url}#pair={tok}"
    return {
        "enabled": enabled, "lan_ip": lan_ip, "companion_url": base_url, "pairing_url": pair_url,
        "pairing_token": tok if enabled else "",
        "token_hint": f"{tok[:4]}••••{tok[-4:]}" if len(tok) >= 8 else "••••",
        "qr_svg": qr_svg.render_qr_svg(pair_url) if enabled else "",
    }

def validate_companion_request(scope: Scope, headers: dict[bytes, bytes], host_name: str, raw_host: str) -> tuple[int, str] | None:
    """Guard non-loopback LAN/Tailscale requests ONLY when Companion Mode is explicitly enabled."""
    root = data_root()
    if not is_companion_enabled(root):
        return 403, "Invalid Host header for local server."
    client = scope.get("client")
    peer_ip = str(client[0]) if client else ""
    if not is_private_lan_or_tailscale_ip(host_name) or (peer_ip and peer_ip != "testclient" and not is_private_lan_or_tailscale_ip(peer_ip)):
        return 403, "Mobile Companion allows private LAN or Tailscale peers only."
    path, method = str(scope.get("path", "")), str(scope.get("method", "GET")).upper()
    if method in {"POST", "PUT", "DELETE", "PATCH"}:
        if raw_orig := headers.get(b"origin", b"").decode("latin-1").strip():
            if urlparse(raw_orig).netloc.lower() != raw_host:
                return 403, "Cross-origin Companion mutation blocked."
    if path in _OPEN_PATHS or path.startswith("/static/"):
        return None
    jar = SimpleCookie()
    with suppress(Exception):
        jar.load(headers.get(b"cookie", b"").decode("latin-1"))
    if COOKIE_NAME in jar and verify_session_cookie(root, jar[COOKIE_NAME].value):
        return None
    auth = headers.get(b"authorization", b"").decode("latin-1").strip()
    if auth.lower().startswith("bearer ") and verify_pairing_token(root, auth[7:].strip()):
        return None
    return 401, "Companion device pairing required."
