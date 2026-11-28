"""Portable non-secret metadata snapshot collector & restorer (agents, skills, memory, autonomy, modules)."""

from __future__ import annotations

import re
from pathlib import Path

from fastapi import HTTPException

from core import person_card
from core.json_store import area_store_path
from core.person_contracts import PersonCardState
from core.routine_contracts import RoutinesState
from core.workflow_contracts import WorkflowState, inactive_import
from features.ui.backup_archive import AREA_SIDECAR_MODELS, bounded_bytes

AREA_SIDECAR_NAMES = tuple(AREA_SIDECAR_MODELS)
_SAFE_SEG_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]{0,79}$")


def collect_portable_meta(root: Path, area: str) -> dict[str, bytes]:
    """Collect non-secret customization snapshots (NEVER secrets, channels tokens, policy, health.json, or local_only facets)."""
    out: dict[str, bytes] = {}
    for fname in ("modules.json", "autonomy.json"):
        p = root / fname
        if p.is_file() and not p.is_symlink():
            out[f"realm_meta/{fname}"] = bounded_bytes(p)
    mem_dir = root / "memory"
    if mem_dir.is_dir() and not mem_dir.is_symlink():
        for fn in ("USER.md", f"{area}.md"):
            mp = mem_dir / fn
            if mp.is_file() and not mp.is_symlink() and _SAFE_SEG_RE.fullmatch(fn):
                out[f"realm_meta/memory/{fn}"] = bounded_bytes(mp)
        area_md = mem_dir / "areas" / f"{area}.MEMORY.md"
        if area_md.is_file() and not area_md.is_symlink() and _SAFE_SEG_RE.fullmatch(area_md.name):
            out[f"realm_meta/memory/areas/{area_md.name}"] = bounded_bytes(area_md)
        pc_path = mem_dir / "person_card.json"
        if pc_path.is_file() and not pc_path.is_symlink():
            safe_pc = person_card.strip_local_only_facets(person_card.load_person_card(root))
            out["realm_meta/memory/person_card.json"] = safe_pc.model_dump_json(indent=2).encode("utf-8")
    sk_dir = root / "skills"
    if sk_dir.is_dir() and not sk_dir.is_symlink():
        for slug_dir in sorted(sk_dir.iterdir()):
            sk = slug_dir / "SKILL.md"
            if slug_dir.is_dir() and not slug_dir.is_symlink() and _SAFE_SEG_RE.fullmatch(slug_dir.name) and sk.is_file() and not sk.is_symlink():
                out[f"realm_meta/skills/{slug_dir.name}/SKILL.md"] = bounded_bytes(sk)
    return out


def plan_portable_meta(entries: dict[str, bytes], root: Path) -> list[tuple[Path, bytes]]:
    """Restore portable data. Instructions and authority stay in the backup for manual review."""
    raw = entries.get("realm_meta/memory/person_card.json")
    target = root / "memory" / "person_card.json"
    if raw is None or target.exists() or target.is_symlink() or target.parent.is_symlink():
        return []
    card = person_card.strip_local_only_facets(PersonCardState.model_validate_json(raw))
    return [(target, card.model_dump_json(indent=2).encode("utf-8"))]


def area_sidecar_paths(entries: dict[str, bytes], area: str, root: Path) -> dict[str, Path]:
    return {name: area_store_path(area, name, root) for name in AREA_SIDECAR_MODELS if name in entries}


def plan_area_sidecars(entries: dict[str, bytes], paths: dict[str, Path]) -> dict[Path, bytes]:
    """Read and validate module stores while their locks are held."""
    writes: dict[Path, bytes] = {}
    for name, path in paths.items():
        model = AREA_SIDECAR_MODELS[name]
        incoming = model.model_validate_json(entries[name])
        current = model.model_validate_json(bounded_bytes(path)) if path.exists() else None
        if isinstance(incoming, WorkflowState):
            old = current if isinstance(current, WorkflowState) else WorkflowState()
            known = {item.id for item in old.workflows}
            if len({item.id for item in incoming.workflows}) != len(incoming.workflows):
                raise ValueError("Backup includes duplicate workflow IDs.")
            workflows = [*old.workflows, *(inactive_import(item) for item in incoming.workflows if item.id not in known)]
            incoming = WorkflowState(workflows=workflows, runs=old.runs)
        elif isinstance(incoming, RoutinesState):
            old = current if isinstance(current, RoutinesState) else RoutinesState()
            known = {item.id for item in old.routines}
            if len({item.id for item in incoming.routines}) != len(incoming.routines):
                raise ValueError("Backup includes duplicate routine IDs.")
            paused = {"enabled": False, "allow_cloud": False, "catch_up_missed": False, "last_slot_key": ""}
            routines = [*old.routines, *(item.model_copy(update=paused) for item in incoming.routines if item.id not in known)]
            incoming = RoutinesState(routines=routines, runs=old.runs if current is not None else incoming.runs)
        elif current is not None and current != incoming and current != model():
            raise HTTPException(status_code=409, detail=f"Existing module data differs ({name}). Restore into a fresh workspace to keep both versions.")
        if current != incoming:
            writes[path] = incoming.model_dump_json(indent=2).encode("utf-8")
    return writes
