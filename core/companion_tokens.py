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
from core.json_store import store_lock

COOKIE_NAME = "realm_companion"
_SECRETS_FILE = ".companion_secrets.json"
DEFAULT_SESSION_TTL_SECONDS = 7 * 24 * 3600
MAX_SESSION_TTL_SECONDS = 14 * 24 * 3600
MAX_CLOCK_SKEW_SECONDS = 60
_MAX_REVOKED = 4096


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
                return data
    return {**rotate_secrets(root), "revoked_sessions": {}}


def load_or_create_secrets(root: Path) -> dict[str, str]:
    with store_lock(_secrets_path(root)):
        st = _read_store(root)
    return {"pairing_token": str(st["pairing_token"]), "cookie_secret": str(st["cookie_secret"])}


def rotate_secrets(root: Path) -> dict[str, str]:
    fresh = {"pairing_token": secrets.token_urlsafe(18), "cookie_secret": secrets.token_urlsafe(32)}
    with store_lock(_secrets_path(root)):
        _write_store(root, {**fresh, "revoked_sessions": {}})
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


def _authenticated_session(raw_value: str, st: dict[str, object], now: float) -> tuple[str, int] | None:
    parts = raw_value.strip().split(".") if len(raw_value) <= 256 and raw_value.isascii() else []
    if len(parts) != 5 or parts[0] != "v2":
        return None
    _, sid, iat_s, exp_s, sig = parts
    if not sid or len(sig) != 64 or not iat_s.isdecimal() or not exp_s.isdecimal():
        return None
    iat, exp = int(iat_s), int(exp_s)
    if not 0 < exp - iat <= MAX_SESSION_TTL_SECONDS or iat > now + MAX_CLOCK_SKEW_SECONDS or now >= exp:
        return None
    expected = _sign_v2(str(st["cookie_secret"]).encode("utf-8"), sid, iat, exp)
    return (sid, exp) if hmac.compare_digest(sig, expected) else None


def _active_revocations(st: dict[str, object], now: float) -> dict[str, int]:
    revoked = st.get("revoked_sessions")
    if isinstance(revoked, list):
        # Earlier releases did not record expiry. Keep each SID for at least the maximum signed lifetime.
        legacy_expiry = int(now) + MAX_SESSION_TTL_SECONDS + MAX_CLOCK_SKEW_SECONDS + 1
        return {sid: legacy_expiry for sid in revoked if isinstance(sid, str)}
    if isinstance(revoked, dict):
        return {sid: exp for sid, exp in revoked.items() if isinstance(sid, str) and type(exp) is int and exp > now}
    return {}


def verify_session_cookie(root: Path, raw_value: str, *, now: float | None = None) -> bool:
    """Accept only a live, authenticated session that has not logged out."""
    cur = time.time() if now is None else now
    with store_lock(_secrets_path(root)):
        st = _read_store(root)
        session = _authenticated_session(raw_value, st, cur)
        return session is not None and session[0] not in _active_revocations(st, cur)


def revoke_session_cookie(root: Path, raw_value: str) -> bool:
    """Persistently revoke a single Companion session ID (used on logout)."""
    with store_lock(_secrets_path(root)):
        st = _read_store(root)
        now = time.time()
        session = _authenticated_session(raw_value, st, now)
        if session is None:
            return False
        sid, expiry = session
        revoked = _active_revocations(st, now)
        if sid in revoked:
            return True
        revoked[sid] = expiry
        if len(revoked) > _MAX_REVOKED:
            # Never make a revoked cookie valid again to keep the store bounded.
            st["cookie_secret"] = secrets.token_urlsafe(32)
            revoked.clear()
        st["revoked_sessions"] = revoked
        _write_store(root, st)
        return True


def verify_pairing_token(root: Path, token: str) -> bool:
    clean = (token or "").strip()
    return bool(clean) and clean.isascii() and hmac.compare_digest(clean, load_or_create_secrets(root)["pairing_token"])

def pair_session(root: Path, token: str) -> str | None:
    with store_lock(_secrets_path(root)):
        return sign_session_cookie(root) if verify_pairing_token(root, token) else None
