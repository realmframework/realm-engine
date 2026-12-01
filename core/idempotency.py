"""Durable 0600 idempotency ledger preventing duplicate side effects across retries & restarts."""

from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

from core.db import atomic_write_text
from core.json_store import store_lock
from core.net_security import scrub_secrets
from core.runtime import data_root

IDEMPOTENCY_FILENAME = ".idempotency_ledger.json"
_MAX_ENTRIES = 512


def _ledger_path(root: Path | None = None) -> Path:
    path = (root or data_root()).resolve() / IDEMPOTENCY_FILENAME
    if path.is_symlink() or path.with_suffix(".json.tmp").is_symlink():
        raise ValueError("Idempotency ledger storage cannot be a symbolic link.")
    return path


def make_idempotency_key(scope: str, *parts: object) -> str:
    """Derive a deterministic SHA-256 idempotency key from a scope and canonical JSON inputs."""
    canonical = json.dumps({"scope": scope, "parts": list(parts)}, sort_keys=True, separators=(",", ":"), default=str)
    return f"{scope}:{hashlib.sha256(canonical.encode('utf-8')).hexdigest()[:32]}"


def _load(path: Path) -> dict[str, dict[str, object]]:
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in raw.items() if isinstance(k, str) and isinstance(v, dict)} if isinstance(raw, dict) else {}


def _save(path: Path, data: dict[str, dict[str, object]]) -> None:
    atomic_write_text(path, json.dumps(data, indent=2, ensure_ascii=False))
    if os.name != "nt":
        os.chmod(path, 0o600)


def _prune(data: dict[str, dict[str, object]], now: float) -> dict[str, dict[str, object]]:
    live = {k: v for k, v in data.items() if float(str(v.get("expires_at") or 0)) > now}
    if len(live) <= _MAX_ENTRIES:
        return live
    ordered = sorted(live.items(), key=lambda kv: float(str(kv[1].get("created_at") or 0)), reverse=True)
    return dict(ordered[:_MAX_ENTRIES])


def claim_or_replay(
    scope: str, key: str, *, ttl_sec: int = 86_400, root: Path | None = None,
) -> tuple[bool, dict[str, object] | None]:
    """Atomically claim (scope, key) or return a cached result / in-progress marker without re-executing."""
    clean = f"{scope}:{key.strip()}"[:160]
    path, now = _ledger_path(root), time.time()
    with store_lock(path):
        data = _prune(_load(path), now)
        if existing := data.get(clean):
            if existing.get("status") == "completed" and isinstance(res := existing.get("result"), dict):
                return False, dict(res)
            return False, {"duplicate_in_progress": True}
        data[clean] = {"status": "in_progress", "created_at": now, "expires_at": now + max(60, int(ttl_sec))}
        _save(path, data)
        return True, None


def complete_key(
    scope: str, key: str, result: dict[str, object], *, ttl_sec: int = 86_400, root: Path | None = None,
) -> None:
    """Mark an idempotency key completed with a bounded, secret-scrubbed result payload."""
    clean = f"{scope}:{key.strip()}"[:160]
    path, now = _ledger_path(root), time.time()
    bounded = {
        str(k)[:64]: (scrub_secrets(str(v))[:4000] if isinstance(v, str) else v)
        for k, v in list(result.items())[:16]
        if isinstance(v, (str, int, float, bool))
    }
    with store_lock(path):
        data = _prune(_load(path), now)
        data[clean] = {"status": "completed", "created_at": now, "expires_at": now + max(60, int(ttl_sec)), "result": bounded}
        _save(path, data)


def release_failed_key(scope: str, key: str, *, root: Path | None = None) -> None:
    """Release an in-progress claim only when execution failed before dispatching side effects."""
    clean = f"{scope}:{key.strip()}"[:160]
    path = _ledger_path(root)
    with store_lock(path):
        data = _load(path)
        if isinstance(cur := data.get(clean), dict) and cur.get("status") == "in_progress":
            data.pop(clean, None)
            _save(path, data)
