"""Single-use, origin-bound approval tokens and prompt escaping for Autonomous Web Pilot."""

from __future__ import annotations

import hmac
import html
import json
import re
import secrets
import threading
import time
from urllib.parse import urlsplit

from core import browser_contracts as bc

_LOCK = threading.Lock()
_PENDING: dict[str, tuple[float, dict[str, object]]] = {}
_TTL_SECONDS = 600.0
_MAX_PENDING = 64
_JSON_OBJ_RE = re.compile(r"\{[\s\S]*\}")
_VALID_ACTIONS = frozenset({"navigate", "scroll", "click", "type", "key", "clip", "done"})


def parse_decision(raw: str) -> dict[str, object]:
    cleaned = re.sub(r"<think>[\s\S]*?(?:</think>|$)", "", raw or "", flags=re.IGNORECASE).strip()
    if m := _JSON_OBJ_RE.search(cleaned):
        try:
            obj = json.loads(m.group(0))
            if isinstance(obj, dict) and str(obj.get("action") or "").lower() in _VALID_ACTIONS:
                return obj
        except ValueError:
            pass
    return {"action": "done", "summary": cleaned[:400] or "Inspected current page."}


def page_origin(url: str) -> str:
    """Return canonical lowercase scheme://host[:port] origin for an http(s) URL."""
    parts = urlsplit((url or "").strip())
    if parts.scheme not in {"http", "https"} or not parts.hostname:
        return ""
    try:
        port = parts.port
    except ValueError:
        return ""
    host = parts.hostname.lower().strip("[]").rstrip(".")
    default_port = 443 if parts.scheme == "https" else 80
    netloc = f"[{host}]" if ":" in host else host
    return f"{parts.scheme}://{netloc}" if (port is None or port == default_port) else f"{parts.scheme}://{netloc}:{port}"


def escape_prompt_field(raw: object, limit: int) -> str:
    return html.escape(str(raw or ""), quote=True)[:limit]


def _fingerprint(step: bc.BrowserPilotStep, area: str, origin: str) -> dict[str, object]:
    return {
        "area": area,
        "origin": origin,
        "action": step.action,
        "x": step.x,
        "y": step.y,
        "text": step.text,
        "url": step.url,
    }


def issue(step: bc.BrowserPilotStep, area: str, origin: str) -> str:
    """Mint a single-use approval token bound to the exact proposed step and live page origin."""
    token = secrets.token_urlsafe(24)
    now = time.monotonic()
    with _LOCK:
        for key in [k for k, (exp, _) in _PENDING.items() if exp <= now]:
            _PENDING.pop(key, None)
        while len(_PENDING) >= _MAX_PENDING:
            _PENDING.pop(next(iter(_PENDING)), None)
        _PENDING[token] = (now + _TTL_SECONDS, _fingerprint(step, area, origin))
    return token


def consume(step: bc.BrowserPilotStep, area: str, current_origin: str) -> bool:
    """Validate and burn an approval token, verifying exact step parameters and unchanged origin."""
    tok = (step.approval_token or "").strip()
    if not tok or not tok.isascii():
        return False
    now = time.monotonic()
    with _LOCK:
        matched_key = next((k for k in _PENDING if hmac.compare_digest(k, tok)), None)
        if matched_key is None:
            return False
        exp, expected = _PENDING.pop(matched_key)
    if exp <= now:
        return False
    return expected == _fingerprint(step, area, current_origin)
