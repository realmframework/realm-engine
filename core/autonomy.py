"""Authentic REALM Framework v2.0 Platform Autonomy Engine & Evidence-Backed Patch Ledger."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import Field

from core import audit_log, policy
from core import json_store as js
from core.contracts import StrictModel

ActionTier = Literal["tier_1", "tier_2", "tier_3"]
AutonomyCeiling = Literal["review_all", "tier_1_only", "tier_1_2", "tier_1_3_patched"]

_CEILING_RANK: dict[AutonomyCeiling, int] = {"review_all": 0, "tier_1_only": 1, "tier_1_2": 2, "tier_1_3_patched": 3}
_TIER_RANK: dict[ActionTier, int] = {"tier_1": 1, "tier_2": 2, "tier_3": 3}

TIER_SPECS: tuple[dict[str, str], ...] = (
    {
        "id": "tier_1", "label": "Tier 1 · Reversible (Player Sees)",
        "rule": "Reversible local action where the Player directly sees what changed (drafts, read/test/lint verification, staged notes).",
    },
    {
        "id": "tier_2", "label": "Tier 2 · Reversible (Character Chain)",
        "rule": "Reversible work that another Character builds on via the Codex before the Player looks (A2A handoffs, multi-node Workflows).",
    },
    {
        "id": "tier_3", "label": "Tier 3 · Irreversible / External / Spend",
        "rule": "Cannot be easily undone, spends money, or visible outside the Realm (git commit/push, deletes, custom commands, write/exec MCP, external publishing). Requires Player approval first.",
    },
)

CEILING_SPECS: tuple[dict[str, str], ...] = (
    {"id": "review_all", "name": "Review All", "summary": "Player approves every Tier 1, Tier 2 & Tier 3 action before execution."},
    {"id": "tier_1_only", "name": "Tier 1 Auto · Pause Chains", "summary": "Auto-runs reversible Tier 1 checks; pauses before Tier 2 Character chains & Tier 3."},
    {"id": "tier_1_2", "name": "Standard REALM v2.0", "summary": "Auto-runs reversible Tier 1–2 work; ALWAYS asks Player before Tier 3 (irreversible/external/spend)."},
    {"id": "tier_1_3_patched", "name": "Patched Execution", "summary": "Evidence-backed REALM Patch allowing trusted Tier 3 execution within hard local security guards."},
)


class AutonomyPatch(StrictModel):
    id: str = Field(..., min_length=1, max_length=40)
    created_at: str = Field(default="", max_length=64)
    scope: str = Field(default="workspace", max_length=80)
    prev_ceiling: AutonomyCeiling
    new_ceiling: AutonomyCeiling
    evidence: str = Field(default="", max_length=800)
    note: str = Field(default="", max_length=400)


class AutonomyState(StrictModel):
    schema_version: int = 1
    workspace_ceiling: AutonomyCeiling = "tier_1_2"
    agent_ceilings: dict[str, AutonomyCeiling] = Field(default_factory=dict)
    patches: list[AutonomyPatch] = Field(default_factory=list, max_length=120)


def autonomy_store_path(root: Path) -> Path:
    if root.is_symlink():
        raise ValueError("Data directory cannot be a symbolic link.")
    path = root / "autonomy.json"
    if path.is_symlink():
        raise ValueError("autonomy.json cannot be a symbolic link.")
    return path


def load_autonomy_state(root: Path) -> AutonomyState:
    path = autonomy_store_path(root)
    with js.store_lock(path):
        state = js.load_model_json(path, AutonomyState, AutonomyState)
    ceiling = policy.load_admin_policy(root).max_autonomy_ceiling
    if ceiling is not None:
        state.workspace_ceiling = min(state.workspace_ceiling, ceiling, key=_CEILING_RANK.__getitem__)
        state.agent_ceilings = {agent: min(value, ceiling, key=_CEILING_RANK.__getitem__) for agent, value in state.agent_ceilings.items()}
    return state


def effective_ceiling(state: AutonomyState, agent_id: str = "") -> AutonomyCeiling:
    aid = agent_id.strip().lower()
    if aid and aid in state.agent_ceilings:
        return state.agent_ceilings[aid]
    return state.workspace_ceiling


def evaluate_action(state: AutonomyState, action_tier: ActionTier, *, agent_id: str = "", explicit_approval: bool = False) -> dict[str, object]:
    """Platform enforcement check: Tiers bound what a Character does, never what it reads."""
    ceiling = effective_ceiling(state, agent_id)
    if explicit_approval or _CEILING_RANK[ceiling] >= _TIER_RANK[action_tier]:
        return {
            "allowed": True, "needs_approval": False, "action_tier": action_tier,
            "effective_ceiling": ceiling, "reason": "Approved by Player." if explicit_approval else f"Permitted under {ceiling}.",
        }
    return {
        "allowed": False, "needs_approval": True, "action_tier": action_tier, "effective_ceiling": ceiling,
        "reason": f"REALM {action_tier.replace('_', ' ').title()} action requires Player approval under '{ceiling}'.",
    }


def apply_autonomy_patch(root: Path, *, scope: str, new_ceiling: AutonomyCeiling, evidence: str = "", note: str = "") -> dict[str, object]:
    """Move an Autonomy boundary strictly via a REALM v2.0 Patch (elevations require evidence)."""
    clean_scope = scope.strip().lower() or "workspace"
    if clean_scope != "workspace" and not clean_scope.startswith("agent:"):
        raise ValueError("Patch scope must be 'workspace' or 'agent:<id>'")
    path = autonomy_store_path(root)
    with js.store_lock(path):
        state = js.load_model_json(path, AutonomyState, AutonomyState)
        if clean_scope == "workspace":
            prev = state.workspace_ceiling
        else:
            aid = clean_scope.split(":", 1)[1].strip()
            if not aid:
                raise ValueError("Agent scope requires an agent id")
            prev = state.agent_ceilings.get(aid, state.workspace_ceiling)

        policy.enforce_autonomy_ceiling(new_ceiling, root)
        if _CEILING_RANK[new_ceiling] > _CEILING_RANK[prev] and len(evidence.strip()) < 8:
            raise ValueError("REALM v2.0 Patch rule: elevating an Autonomy Tier requires documented evidence (min 8 chars).")

        patch = AutonomyPatch(
            id=js.new_id("pat"), created_at=js.utc_now(), scope=clean_scope,
            prev_ceiling=prev, new_ceiling=new_ceiling, evidence=evidence.strip(), note=note.strip(),
        )
        if clean_scope == "workspace":
            state.workspace_ceiling = new_ceiling
        else:
            state.agent_ceilings[clean_scope.split(":", 1)[1].strip()] = new_ceiling
        state.patches = [patch, *state.patches][:120]
        path.parent.mkdir(parents=True, exist_ok=True)
        js.save_model_json(state, path, AutonomyState)
        audit_log.record_audit_event(root, "autonomy_patch", actor=clean_scope, detail=f"{prev} -> {new_ceiling}: {note or evidence}")
    return {"patch": patch.model_dump(), "autonomy": get_autonomy_overview(root)}


def get_autonomy_overview(root: Path) -> dict[str, object]:
    st = load_autonomy_state(root)
    return {
        "workspace_ceiling": st.workspace_ceiling,
        "agent_ceilings": dict(st.agent_ceilings),
        "patches": [p.model_dump() for p in st.patches],
        "tiers": list(TIER_SPECS),
        "ceilings": list(CEILING_SPECS),
    }
