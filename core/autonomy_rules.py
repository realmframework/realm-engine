"""Deterministic REALM v2.0 Action Tier classifiers for Workflows, MCP Client Hub, and Copilot."""

from __future__ import annotations

import re
from pathlib import Path

from core import autonomy
from core.autonomy import ActionTier

_WF_READ_KINDS = frozenset({"trigger", "vault_search", "condition", "decision"})
_MCP_MUTATING_RE = re.compile(
    r"(^|[_\-.])(write|edit|delete|del|remove|rm|exec|execute|run|shell|eval|post|put|patch|create|update|send|publish|push|commit|drop|set)([_\-.]|$)",
    re.IGNORECASE,
)


def workflow_node_tier(kind: str) -> ActionTier | None:
    """Tiers bound actions only, never reads: triggers/search/conditions are never gated."""
    if kind in _WF_READ_KINDS:
        return None
    if kind == "web_pilot_read":
        return "tier_1"
    if kind == "mcp_tool":
        return "tier_3"
    return "tier_2"


def mcp_tool_tier(policy: str, transport: str, tool_name: str) -> ActionTier:
    """Classify an MCP tool call into Tier 1 (local read) vs. Tier 3 (remote or write/exec)."""
    if policy == "ask" or transport == "http" or _MCP_MUTATING_RE.search(tool_name.strip()):
        return "tier_3"
    return "tier_1"


def copilot_action_tier(kind: str) -> ActionTier:
    """Classify a Copilot proposal: local reversible edits = Tier 1, Character/Pipeline changes = Tier 2."""
    if kind in {"upsert_agent", "upsert_workflow"}:
        return "tier_2"
    return "tier_1"


def check_action_gate(root: Path, tier: ActionTier, *, agent_id: str = "", approved: bool = False) -> dict[str, object]:
    """Evaluate a REALM v2.0 action tier against persisted workspace/agent ceilings."""
    state = autonomy.load_autonomy_state(root)
    return autonomy.evaluate_action(state, tier, agent_id=agent_id, explicit_approval=approved)
