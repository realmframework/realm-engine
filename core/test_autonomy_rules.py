"""Unit tests for REALM v2.0 deterministic Action Tier classifiers across Workflows, MCP, and Copilot."""

from __future__ import annotations

from pathlib import Path

from core import autonomy, autonomy_rules


def test_workflow_node_tier_never_gates_reads_and_marks_actions_tier2() -> None:
    for read_kind in ("trigger", "vault_search", "condition"):
        assert autonomy_rules.workflow_node_tier(read_kind) is None
    for act_kind in ("run_agent", "extract_tasks", "generate_slides", "save_guide", "log_impact"):
        assert autonomy_rules.workflow_node_tier(act_kind) == "tier_2"


def test_mcp_tool_tier_separates_local_reads_from_remote_and_mutating_calls() -> None:
    assert autonomy_rules.mcp_tool_tier("allow", "stdio", "realm_list_agents") == "tier_1"
    assert autonomy_rules.mcp_tool_tier("allow", "stdio", "search_docs") == "tier_1"
    assert autonomy_rules.mcp_tool_tier("ask", "stdio", "realm_list_agents") == "tier_3"
    assert autonomy_rules.mcp_tool_tier("allow", "http", "search_docs") == "tier_3"
    for mut in ("write_file", "delete_note", "exec_shell", "create_issue", "git_push"):
        assert autonomy_rules.mcp_tool_tier("allow", "stdio", mut) == "tier_3"


def test_copilot_action_tier_and_gate_evaluation(tmp_path: Path) -> None:
    assert autonomy_rules.copilot_action_tier("update_document") == "tier_1"
    assert autonomy_rules.copilot_action_tier("create_task") == "tier_1"
    assert autonomy_rules.copilot_action_tier("upsert_agent") == "tier_2"
    assert autonomy_rules.copilot_action_tier("upsert_workflow") == "tier_2"

    # Under default tier_1_2: Tier 1 & Tier 2 allowed; Tier 3 needs Player approval
    assert autonomy_rules.check_action_gate(tmp_path, "tier_1")["allowed"] is True
    assert autonomy_rules.check_action_gate(tmp_path, "tier_2")["allowed"] is True
    assert autonomy_rules.check_action_gate(tmp_path, "tier_3")["needs_approval"] is True

    # Under tier_1_only: Tier 1 allowed, Tier 2 pauses for Player approval unless approved=True
    autonomy.apply_autonomy_patch(tmp_path, scope="workspace", new_ceiling="tier_1_only")
    assert autonomy_rules.check_action_gate(tmp_path, "tier_1")["allowed"] is True
    assert autonomy_rules.check_action_gate(tmp_path, "tier_2")["needs_approval"] is True
    assert autonomy_rules.check_action_gate(tmp_path, "tier_2", approved=True)["allowed"] is True
