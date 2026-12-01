"""Zero-dependency destination-bound placeholder secret broker (OpenShell pattern)."""

from __future__ import annotations

import json
import os
import re
from collections.abc import Iterable
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from pydantic import Field

from core.audit_log import record_audit_event
from core.contracts import StrictModel
from core.db import atomic_write_text
from core.json_store import store_lock, utc_now
from core.net_security import is_loopback_ip, scrub_secrets
from core.runtime import data_root
from core.vault_origin import canonical_origin

BOUND_SECRETS_FILENAME = ".bound_secrets.json"
_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
_PLACEHOLDER_RE = re.compile(r"\{\{\s*secret:([a-z0-9][a-z0-9_-]{0,63})\s*\}\}")
_MAX_SECRETS = 128


class BoundSecretUpsert(StrictModel):
    slug: str = Field(..., min_length=1, max_length=64)
    bound_origin: str = Field(..., min_length=1, max_length=240)
    value: str = Field(..., min_length=1, max_length=4096)
    note: str = Field(default="", max_length=240)


def _store_path(root: Path | None = None) -> Path:
    path = (root or data_root()).resolve() / BOUND_SECRETS_FILENAME
    if path.is_symlink() or path.with_suffix(".json.tmp").is_symlink():
        raise ValueError("Bound secret storage cannot be a symbolic link.")
    return path

def _validate_origin(raw: str) -> str:
    canon = canonical_origin(raw, allow_bare=False)
    host = (urlparse(canon).hostname or "").lower().strip("[]").rstrip(".") if canon else ""
    if not canon:
        raise ValueError("Bound origin must be an explicit http://localhost[:port] or https://host[:port] origin.")
    if canon.startswith("http://") and host != "localhost" and not is_loopback_ip(host):
        raise ValueError("Non-loopback bound secrets require an https:// origin.")
    return canon

def _load_raw(root: Path | None = None) -> dict[str, dict[str, str]]:
    path = _store_path(root)
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in data.items() if isinstance(k, str) and isinstance(v, dict)} if isinstance(data, dict) else {}

def _save_raw(entries: dict[str, dict[str, str]], root: Path | None = None) -> None:
    path = _store_path(root)
    atomic_write_text(path, json.dumps(entries, indent=2, ensure_ascii=False))
    if os.name != "nt":
        os.chmod(path, 0o600)

def _meta(slug: str, item: dict[str, str]) -> dict[str, str]:
    val = str(item.get("value") or "")
    return {"slug": slug, "placeholder": f"{{{{secret:{slug}}}}}", "bound_origin": str(item.get("bound_origin") or ""), "note": str(item.get("note") or ""), "value_hint": f"••••{val[-4:]}" if len(val) >= 8 else "••••", "updated_at": str(item.get("updated_at") or "")}


def list_bound_secrets(*, root: Path | None = None) -> list[dict[str, str]]:
    """Return non-secret metadata for all configured destination-bound secrets."""
    with store_lock(_store_path(root)):
        entries = _load_raw(root)
    return [_meta(slug, entries[slug]) for slug in sorted(entries)]

def upsert_bound_secret(slug: str, bound_origin: str, value: str, note: str = "", *, root: Path | None = None) -> dict[str, str]:
    """Create or update a destination-bound secret in 0600 storage."""
    clean_slug = slug.strip().lower()
    if not _SLUG_RE.fullmatch(clean_slug):
        raise ValueError("Secret slug must be lowercase letters, digits, hyphens, or underscores (1–64 chars).")
    canon_origin, secret_val = _validate_origin(bound_origin), value.strip()
    if not secret_val or any(ord(c) < 32 or ord(c) == 127 for c in secret_val):
        raise ValueError("Secret value cannot be empty or contain control characters.")
    with store_lock(_store_path(root)):
        entries = _load_raw(root)
        if clean_slug not in entries and len(entries) >= _MAX_SECRETS:
            raise ValueError(f"Maximum of {_MAX_SECRETS} bound secrets reached.")
        entries[clean_slug] = {"bound_origin": canon_origin, "value": secret_val, "note": note.strip()[:240], "updated_at": utc_now()}
        _save_raw(entries, root)
    record_audit_event(root or data_root(), "bound_secret_saved", detail=f"slug={clean_slug}, origin={canon_origin}")
    return _meta(clean_slug, entries[clean_slug])

def delete_bound_secret(slug: str, *, root: Path | None = None) -> bool:
    clean_slug = slug.strip().lower()
    with store_lock(_store_path(root)):
        entries = _load_raw(root)
        removed = entries.pop(clean_slug, None) is not None
        if removed:
            _save_raw(entries, root)
    if removed:
        record_audit_event(root or data_root(), "bound_secret_deleted", detail=f"slug={clean_slug}")
    return removed

def contains_secret_placeholder(value: object) -> bool:
    if isinstance(value, str):
        return bool(_PLACEHOLDER_RE.search(value))
    if isinstance(value, (list, tuple)):
        return any(contains_secret_placeholder(item) for item in value)
    return isinstance(value, dict) and any(contains_secret_placeholder(k) or contains_secret_placeholder(v) for k, v in value.items())

def resolve_for_origin(value: Any, destination_url: str, *, root: Path | None = None) -> tuple[Any, tuple[str, ...]]:
    """Inject real secrets ONLY when destination_url matches every referenced secret's exact bound origin."""
    if not contains_secret_placeholder(value):
        return value, ()
    dest_origin = canonical_origin(destination_url, allow_bare=False)
    dest_host = (urlparse(dest_origin).hostname or "").lower().strip("[]").rstrip(".") if dest_origin else ""
    if not dest_origin or (dest_origin.startswith("http://") and dest_host != "localhost" and not is_loopback_ip(dest_host)):
        record_audit_event(root or data_root(), "secret_broker_denied", detail=f"invalid_dest={dest_origin or 'invalid'}")
        raise PermissionError("Bound secrets require an exact https:// (or loopback http://) destination origin.")
    with store_lock(_store_path(root)):
        entries = _load_raw(root)
    used: list[str] = []
    def _sub(text: str) -> str:
        def _repl(match: re.Match[str]) -> str:
            slug, item = match.group(1), entries.get(match.group(1))
            if not isinstance(item, dict) or not item.get("value"):
                record_audit_event(root or data_root(), "secret_broker_denied", detail=f"missing={slug}")
                raise PermissionError(f"Bound secret '{slug}' is not configured.")
            if (bound := str(item.get("bound_origin") or "")) != dest_origin:
                record_audit_event(root or data_root(), "secret_broker_denied", detail=f"slug={slug}, bound={bound}, dest={dest_origin}")
                raise PermissionError(f"Secret '{slug}' is bound to {bound} and cannot be sent to {dest_origin}.")
            if (val := str(item["value"])) not in used:
                used.append(val)
            return val
        return _PLACEHOLDER_RE.sub(_repl, text)
    def _walk(node: Any) -> Any:
        if isinstance(node, str):
            return _sub(node)
        return [_walk(i) for i in node] if isinstance(node, list) else ({_sub(str(k)): _walk(v) for k, v in node.items()} if isinstance(node, dict) else node)
    return _walk(value), tuple(used)

def redact_resolved(text: str, secrets: Iterable[str]) -> str:
    out = text
    for sec in secrets:
        if sec:
            out = out.replace(sec, "[REDACTED_BOUND_SECRET]")
    return scrub_secrets(out)
