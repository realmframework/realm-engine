"""Portable non-secret metadata snapshot collector & restorer (agents, skills, memory, autonomy, modules)."""

from __future__ import annotations

import re
from pathlib import Path

from core import person_card
from core.browser_contracts import BrowserPilotState
from core.impact_contracts import FocusState, ImpactLedgerState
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
