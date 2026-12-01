"""Turn-level workspace file checkpoints and atomic 1-click Rewind for Agentic Harness runs."""

from __future__ import annotations

import os
import re
from contextlib import suppress
from pathlib import Path

from core import harness_contracts as hc
from core import json_store as js
from core.db import atomic_write_text

_CP_DIR = ".harness_checkpoints"
_SAFE_RE = re.compile(r"[^a-zA-Z0-9_-]+")
_MAX_SNAP_BYTES = 512 * 1024


def _area_cp_dir(root: Path, area: str) -> Path:
    base = root.resolve() / _CP_DIR
    safe_area = _SAFE_RE.sub("_", (area or "knowledge_base").strip())[:64] or "knowledge_base"
    target = (base / safe_area).resolve()
    if not target.is_relative_to(base.resolve()) or base.is_symlink() or target.is_symlink():
        raise ValueError("Checkpoint directory path invalid.")
    return target


def snapshot_before_write(
    snaps: dict[str, hc.CheckpointFileSnap],
    workspace_dir: Path,
    rel_path: str,
) -> None:
    """Capture original file content ONCE per relative path before the first mutation in a turn."""
    norm = Path(rel_path).as_posix()
    if norm in snaps or len(snaps) >= 40:
        return
    base = workspace_dir.resolve()
    target = (base / norm).resolve()
    if not target.is_relative_to(base) or target.is_symlink():
        return
    if target.is_file():
        raw = target.read_bytes()
        if len(raw) > _MAX_SNAP_BYTES:
            return
        snaps[norm] = hc.CheckpointFileSnap(rel_path=norm, existed=True, before_content=raw.decode("utf-8", errors="replace"))
    else:
        snaps[norm] = hc.CheckpointFileSnap(rel_path=norm, existed=False, before_content="")


def save_checkpoint(
    root: Path,
    area: str,
    run_id: str,
    summary: str,
    snaps: dict[str, hc.CheckpointFileSnap],
    *,
    checkpoint_id: str = "",
) -> hc.TurnCheckpoint | None:
    """Persist a turn checkpoint containing all modified/created file snapshots."""
    if not snaps:
        return None
    cp_dir = _area_cp_dir(root, area)
    cp_dir.mkdir(parents=True, exist_ok=True)
    safe_cid = _SAFE_RE.sub("", checkpoint_id)[:48]
    cid = safe_cid if safe_cid.startswith("cp_") else js.new_id("cp")
    cp = hc.TurnCheckpoint(
        id=cid,
        area=area or "knowledge_base",
        run_id=run_id,
        created_at=js.utc_now(),
        summary=summary.strip()[:240] or f"Edited {len(snaps)} file(s)",
        files=list(snaps.values())[:40],
    )
    path = cp_dir / f"{cp.id}.json"
    js.save_model_json(cp, path, hc.TurnCheckpoint)
    if os.name != "nt":
        with suppress(OSError):
            os.chmod(path, 0o600)
    # Keep newest 25 checkpoints per area
    files = sorted(cp_dir.glob("cp_*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    for stale in files[25:]:
        with suppress(OSError):
            stale.unlink()
    return cp


def persist_pre_tool_checkpoint(
    root: Path,
    area: str,
    run_id: str,
    summary: str,
    workspace_dir: Path,
    rel_path: str,
    snaps: dict[str, hc.CheckpointFileSnap],
) -> hc.TurnCheckpoint | None:
    """Capture original file bytes AND atomically persist the checkpoint BEFORE any mutating tool runs."""
    snapshot_before_write(snaps, workspace_dir, rel_path)
    return save_checkpoint(root, area, run_id, summary, snaps, checkpoint_id=f"cp_{run_id}")


def list_checkpoints(root: Path, area: str, limit: int = 12) -> list[dict[str, object]]:
    cp_dir = _area_cp_dir(root, area)
    if not cp_dir.is_dir():
        return []
    out: list[dict[str, object]] = []
    for p in sorted(cp_dir.glob("cp_*.json"), key=lambda x: x.stat().st_mtime, reverse=True)[:limit]:
        if p.is_symlink():
            continue
        with suppress(OSError, ValueError):
            cp = hc.TurnCheckpoint.model_validate_json(p.read_text(encoding="utf-8"))
            out.append({"id": cp.id, "run_id": cp.run_id, "created_at": cp.created_at, "summary": cp.summary, "files": [f.rel_path for f in cp.files]})
    return out


def rewind_checkpoint(root: Path, area: str, workspace_dir: Path, checkpoint_id: str) -> dict[str, object]:
    """Atomically restore all files captured in checkpoint_id (and remove newly created ones)."""
    safe_id = _SAFE_RE.sub("", checkpoint_id or "")[:48]
    cp_path = (_area_cp_dir(root, area) / f"{safe_id}.json").resolve()
    if not cp_path.is_file() or cp_path.is_symlink():
        raise FileNotFoundError(f"Checkpoint not found: {checkpoint_id}")
    cp = hc.TurnCheckpoint.model_validate_json(cp_path.read_text(encoding="utf-8"))
    base = workspace_dir.resolve()
    restored: list[str] = []
    removed: list[str] = []
    for snap in cp.files:
        target = (base / snap.rel_path).resolve()
        if not target.is_relative_to(base) or target.is_symlink():
            continue
        if snap.existed:
            target.parent.mkdir(parents=True, exist_ok=True)
            atomic_write_text(target, snap.before_content)
            restored.append(snap.rel_path)
        elif target.is_file():
            target.unlink(missing_ok=True)
            removed.append(snap.rel_path)
    return {"ok": True, "checkpoint_id": cp.id, "restored": restored, "removed": removed}
