"""Companion 0600 secrets, signed expiring v2 session cookies, and server-side revocation."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import time
from contextlib import suppress
from pathlib import Path

from core.db import atomic_write_text

COOKIE_NAME = "realm_companion"
_SECRETS_FILE = ".companion_secrets.json"
DEFAULT_SESSION_TTL_SECONDS = 7 * 24 * 3600
MAX_SESSION_TTL_SECONDS = 14 * 24 * 3600
MAX_CLOCK_SKEW_SECONDS = 60
_MAX_REVOKED = 256


def session_ttl_seconds() -> int:
    raw = os.environ.get("REALM_COMPANION_SESSION_TTL_SECONDS", "").strip()
    if raw:
        with suppress(ValueError):
            return max(60, min(MAX_SESSION_TTL_SECONDS, int(raw)))
    return DEFAULT_SESSION_TTL_SECONDS


def _secrets_path(root: Path) -> Path:
    p = root / _SECRETS_FILE
    if p.is_symlink():
        raise ValueError("Companion secrets file cannot be a symbolic link.")
    return p


def _write_store(root: Path, data: dict[str, object]) -> None:
    p = _secrets_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_text(p, json.dumps(data, indent=2), mode=0o600)
    if os.name != "nt":
        with suppress(OSError):
            os.chmod(p, 0o600)


def _read_store(root: Path) -> dict[str, object]:
    p = _secrets_path(root)
    if p.is_file():
        with suppress(OSError, ValueError):
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("pairing_token") and data.get("cookie_secret"):
                rev = data.get("revoked_sessions")
                return {
                    "pairing_token": str(data["pairing_token"]),
                    "cookie_secret": str(data["cookie_secret"]),
                    "revoked_sessions": [str(x) for x in rev if isinstance(x, str)][-_MAX_REVOKED:] if isinstance(rev, list) else [],
                }
    fresh = rotate_secrets(root)
    return {**fresh, "revoked_sessions": []}


def load_or_create_secrets(root: Path) -> dict[str, str]:
    st = _read_store(root)
    return {"pairing_token": str(st["pairing_token"]), "cookie_secret": str(st["cookie_secret"])}


def rotate_secrets(root: Path) -> dict[str, str]:
    fresh = {"pairing_token": secrets.token_urlsafe(18), "cookie_secret": secrets.token_urlsafe(32)}
    _write_store(root, {**fresh, "revoked_sessions": []})
    return fresh


def _sign_v2(secret_bytes: bytes, sid: str, iat: int, exp: int) -> str:
    return hmac.new(secret_bytes, f"v2.{sid}.{iat}.{exp}".encode(), hashlib.sha256).hexdigest()


def sign_session_cookie(root: Path, *, now: float | None = None, ttl_seconds: int | None = None) -> str:
    """Mint a signed v2 session cookie containing per-device sid, issued-at, and server-enforced expiry."""
    sec = load_or_create_secrets(root)["cookie_secret"].encode("utf-8")
    iat = int(time.time() if now is None else now)
    ttl = max(60, min(MAX_SESSION_TTL_SECONDS, int(session_ttl_seconds() if ttl_seconds is None else ttl_seconds)))
    exp = iat + ttl
    sid = secrets.token_urlsafe(12).replace(".", "_")
    return f"v2.{sid}.{iat}.{exp}.{_sign_v2(sec, sid, iat, exp)}"


def extract_session_id(raw_value: str) -> str:
    parts = (raw_value or "").strip().split(".")
    return parts[1] if len(parts) == 5 and parts[0] == "v2" and parts[1] else ""


def verify_session_cookie(root: Path, raw_value: str, *, now: float | None = None) -> bool:
    """Verify HMAC-SHA256 integrity, server-side iat/exp lifetime, clock skew, and revocation list."""
    parts = (raw_value or "").strip().split(".")
    if len(parts) != 5 or parts[0] != "v2":
        return False
    _, sid, iat_s, exp_s, sig = parts
    if not sid or not sig or not iat_s.isdigit() or not exp_s.isdigit():
        return False
    iat, exp = int(iat_s), int(exp_s)
    if exp <= iat or (exp - iat) > MAX_SESSION_TTL_SECONDS:
        return False
    cur = time.time() if now is None else float(now)
    if iat > cur + MAX_CLOCK_SKEW_SECONDS or cur >= exp:
        return False
    st = _read_store(root)
    revoked = st.get("revoked_sessions")
    if isinstance(revoked, list) and sid in revoked:
        return False
    expected = _sign_v2(str(st["cookie_secret"]).encode("utf-8"), sid, iat, exp)
    return hmac.compare_digest(sig, expected)


def revoke_session_cookie(root: Path, raw_value: str) -> bool:
    """Persistently revoke a single Companion session ID (used on logout)."""
    sid = extract_session_id(raw_value)
    if not sid:
        return False
    st = _read_store(root)
    raw_rev = st.get("revoked_sessions")
    revoked = list(raw_rev) if isinstance(raw_rev, list) else []
    if sid not in revoked:
        revoked.append(sid)
        st["revoked_sessions"] = revoked[-_MAX_REVOKED:]
        _write_store(root, st)
    return True


def verify_pairing_token(root: Path, token: str) -> bool:
    clean = (token or "").strip()
    return bool(clean) and hmac.compare_digest(clean, load_or_create_secrets(root)["pairing_token"])
