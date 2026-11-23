"""Portable non-secret metadata snapshot collector & restorer (agents, skills, memory, autonomy, modules)."""

from __future__ import annotations

import re
from pathlib import Path

from core import person_card
from core.autonomy import AutonomyState
from core.browser_contracts import BrowserPilotState
from core.db import atomic_write_bytes
from core.impact_contracts import FocusState, ImpactLedgerState
from core.module_contracts import ModulesState
from core.person_contracts import PersonCardState
from core.programming_contracts import ProgrammingState
from core.req_contracts import RequirementsState
from core.routine_contracts import RoutinesState
from core.seo_contracts import SeoStudioState
from core.social_contracts import SocialStudioState
from core.work_contracts import WorkBoardState
from core.workflow_contracts import WorkflowState
from features.ui.backup_archive import bounded_bytes

AREA_SIDECAR_MODELS = (
    ("work_board.json", WorkBoardState),
    ("impact_ledger.json", ImpactLedgerState),
    ("focus_engine.json", FocusState),
    ("workflows.json", WorkflowState),
    ("routines.json", RoutinesState),
    ("requirements.json", RequirementsState),
    ("seo_studio.json", SeoStudioState),
    ("programming.json", ProgrammingState),
    ("browser_pilot.json", BrowserPilotState),
    ("social_studio.json", SocialStudioState),
)
AREA_SIDECAR_NAMES = tuple(name for name, _ in AREA_SIDECAR_MODELS)
_SAFE_SEG_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]{0,79}$")


def is_backup_meta_path(name: str) -> bool:
    """Allow strictly bounded non-secret REALM metadata snapshots under realm_meta/."""
    parts = name.split("/")
    if len(parts) < 2 or parts[0] != "realm_meta":
        return False
    if parts in (["realm_meta", "modules.json"], ["realm_meta", "autonomy.json"], ["realm_meta", "memory", "person_card.json"]):
        return True
    if len(parts) == 3 and parts[1] in {"memory", "agents"} and parts[2].endswith(".md") and _SAFE_SEG_RE.fullmatch(parts[2]):
        return True
    if len(parts) == 4 and parts[1] == "memory" and parts[2] == "areas" and parts[3].endswith(".md") and _SAFE_SEG_RE.fullmatch(parts[3]):
        return True
    return len(parts) == 4 and parts[1] == "skills" and _SAFE_SEG_RE.fullmatch(parts[2]) is not None and parts[3] == "SKILL.md"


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
    for sub, suffix in (("agents", ".md"),):
        d = root / sub
        if d.is_dir() and not d.is_symlink():
            for p in sorted(d.iterdir()):
                if p.is_file() and not p.is_symlink() and p.name.endswith(suffix) and _SAFE_SEG_RE.fullmatch(p.name):
                    out[f"realm_meta/{sub}/{p.name}"] = bounded_bytes(p)
    sk_dir = root / "skills"
    if sk_dir.is_dir() and not sk_dir.is_symlink():
        for slug_dir in sorted(sk_dir.iterdir()):
            sk = slug_dir / "SKILL.md"
            if slug_dir.is_dir() and not slug_dir.is_symlink() and _SAFE_SEG_RE.fullmatch(slug_dir.name) and sk.is_file() and not sk.is_symlink():
                out[f"realm_meta/skills/{slug_dir.name}/SKILL.md"] = bounded_bytes(sk)
    return out


def restore_portable_meta(entries: dict[str, bytes], root: Path) -> int:
    """Non-destructively restore missing portable metadata snapshots without clobbering existing files."""
    restored = 0
    for name, raw in entries.items():
        if not is_backup_meta_path(name):
            continue
        rel = Path(*name.split("/")[1:])
        target = (root / rel).resolve()
        if not target.is_relative_to(root.resolve()) or target.is_symlink() or target.exists():
            continue
        if name == "realm_meta/modules.json":
            ModulesState.model_validate_json(raw.decode("utf-8"))
        elif name == "realm_meta/autonomy.json":
            AutonomyState.model_validate_json(raw.decode("utf-8"))
        elif name == "realm_meta/memory/person_card.json":
            PersonCardState.model_validate_json(raw.decode("utf-8"))
        target.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_bytes(target, raw)
        restored += 1
    return restored
