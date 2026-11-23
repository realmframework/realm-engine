"""Append-only structured audit trail (0600 JSONL + CSV export) for governance & DPO review."""

from __future__ import annotations

import csv
import io
import json
import os
from pathlib import Path

from core.json_store import store_lock, utc_now
from core.net_security import scrub_secrets

_MAX_AUDIT_BYTES = 10 * 1024 * 1024
_CSV_PREFIX_GUARD = ("=", "+", "-", "@", "\t", "\r")
_COLUMNS = ("timestamp", "event", "area", "actor", "provider", "model", "external_egress", "detail")


def audit_log_path(root: Path) -> Path:
    logs_dir = root / "logs"
    path = logs_dir / "audit.jsonl"
    if root.is_symlink() or logs_dir.is_symlink() or path.is_symlink():
        raise ValueError("Audit log path cannot be a symbolic link.")
    return path


def _safe_csv_cell(val: object) -> str:
    txt = str(val if val is not None else "")
    return "'" + txt if txt and txt[0] in _CSV_PREFIX_GUARD else txt


def record_audit_event(
    root: Path,
    event: str,
    *,
    area: str = "",
    actor: str = "",
    provider: str = "",
    model: str = "",
    external_egress: bool = False,
    detail: str = "",
) -> None:
    """Append one secret-scrubbed JSONL audit event with owner-only 0600 permissions."""
    try:
        path = audit_log_path(root)
        entry = {
            "timestamp": utc_now(),
            "event": event.strip()[:64] or "event",
            "area": area.strip()[:80],
            "actor": actor.strip()[:64],
            "provider": provider.strip()[:40],
            "model": model.strip()[:120],
            "external_egress": bool(external_egress),
            "detail": scrub_secrets(detail.strip())[:400],
        }
        line = json.dumps(entry, ensure_ascii=False) + "\n"
        with store_lock(path):
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.is_file() and path.stat().st_size >= _MAX_AUDIT_BYTES:
                backup = path.with_suffix(".jsonl.1")
                if not backup.is_symlink():
                    path.replace(backup)
            flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0)
            fd = os.open(path, flags, 0o600)
            try:
                os.write(fd, line.encode("utf-8"))
                os.fsync(fd)
            finally:
                os.close(fd)
            if os.name == "posix":
                os.chmod(path, 0o600)
    except (OSError, ValueError):
        return


def read_audit_events(root: Path, *, limit: int = 200) -> list[dict[str, object]]:
    """Return newest-first structured audit entries from audit.jsonl (bounded)."""
    try:
        path = audit_log_path(root)
        if not path.is_file():
            return []
        with store_lock(path):
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except (OSError, ValueError):
        return []
    out: list[dict[str, object]] = []
    for raw in reversed(lines[-max(1, min(limit, 2000)) :]):
        if not raw.strip():
            continue
        try:
            obj = json.loads(raw)
        except ValueError:
            continue
        if isinstance(obj, dict):
            out.append(obj)
    return out


def export_audit_jsonl(root: Path) -> str:
    """Return chronological JSONL export of recorded audit events."""
    events = list(reversed(read_audit_events(root, limit=2000)))
    return "".join(json.dumps(ev, ensure_ascii=False) + "\n" for ev in events)


def export_audit_csv(root: Path) -> str:
    """Return formula-safe CSV export of recorded audit events."""
    events = list(reversed(read_audit_events(root, limit=2000)))
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(_COLUMNS)
    for ev in events:
        writer.writerow([_safe_csv_cell(ev.get(col, "")) for col in _COLUMNS])
    return buf.getvalue()
