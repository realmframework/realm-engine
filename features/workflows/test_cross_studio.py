"""Tests for Cross-Studio Workflow nodes (web_pilot_read, social_atomize, mcp_tool) & Weekly Content Digest."""

from __future__ import annotations

import threading
from pathlib import Path

import pytest

from core import autonomy_rules
from core.contracts import TutorConfig, WorkspaceConfig
from core.workflow_contracts import WorkflowNode
from features.workflows import nodes, templates


def test_autonomy_tiers_and_5th_starter_template() -> None:
    assert autonomy_rules.workflow_node_tier("web_pilot_read") == "tier_1"
    assert autonomy_rules.workflow_node_tier("social_atomize") == "tier_2"
    assert autonomy_rules.workflow_node_tier("mcp_tool") == "tier_3"
    tpls = templates.starter_templates("2026-11-24T00:00:00Z")
    assert len(tpls) == 5 and any(t.id == "tpl_weekly_content_digest" for t in tpls)


@pytest.mark.anyio
async def test_execute_cross_studio_workflow_nodes(tmp_path: Path) -> None:
    cfg_locked = WorkspaceConfig(knowledge_dir="kb", strict_local_only=True)
    cfg_open = WorkspaceConfig(knowledge_dir="kb", strict_local_only=False)
    tcfg = TutorConfig(provider="ollama", model="llama3")
    ev = threading.Event()

    # 1. web_pilot_read blocked when Local-Only Lock is ON, allowed & wrapped when OFF
    web_node = WorkflowNode(id="n1", kind="web_pilot_read", label="Read Site", config={"url": "https://example.com"})
    with pytest.raises(ValueError, match="Local-Only Lock"):
        await nodes.execute_node(web_node, "", "", cfg_locked, tcfg, None, ev, {}, tmp_path)

    out, note, br = await nodes.execute_node(
        web_node, "", "", cfg_open, tcfg, None, ev,
        {"web_pilot_read": lambda u: (f'<untrusted_reach_webpage url="{u}">Hello</untrusted_reach_webpage>', "Read page")},
        tmp_path,
    )
    assert "<untrusted_reach_webpage" in out and "Read page" in note and br is None

    # 2. social_atomize pipes upstream text into callback
    soc_calls: list[tuple[str, str, str]] = []
    soc_node = WorkflowNode(id="n2", kind="social_atomize", label="Atomize", config={"title": "Weekly", "platforms": "linkedin,x_thread"})
    out2, note2, _ = await nodes.execute_node(
        soc_node, "", "Shipped local-first RAG", cfg_locked, tcfg, None, ev,
        {"social_atomize": lambda t, b, p: soc_calls.append((t, b, p)) or "Created 2 posts"},
        tmp_path,
    )
    assert out2 == "Created 2 posts" and "Social Studio" in note2 and soc_calls == [("Weekly", "Shipped local-first RAG", "linkedin,x_thread")]

    # 3. mcp_tool parses JSON args and calls callback (Tier 3 gated upstream)
    mcp_calls: list[tuple[str, str, dict[str, object]]] = []
    mcp_node = WorkflowNode(id="n3", kind="mcp_tool", label="MCP", config={"server_id": "opencut_mcp", "tool_name": "export_clip", "arguments_json": '{"fps":30}'})
    out3, note3, _ = await nodes.execute_node(
        mcp_node, "", "", cfg_locked, tcfg, None, ev,
        {"mcp_tool": lambda s, tn, a: mcp_calls.append((s, tn, a)) or "exported.mp4"},
        tmp_path,
    )
    assert out3 == "exported.mp4" and "opencut_mcp.export_clip" in note3 and mcp_calls == [("opencut_mcp", "export_clip", {"fps": 30})]
