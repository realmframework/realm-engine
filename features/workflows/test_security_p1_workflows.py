"""Adversarial & legitimate regression tests for Workflow P1 strict_local_only & policy enforcement."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest

from core.contracts import TutorConfig, WorkspaceConfig
from core.workflow_contracts import WorkflowDefinition, WorkflowNode, WorkflowState
from features.workflows import approvals, extra_nodes, store


def test_p1_workflow_can_dispatch_rejects_strict_local_only_drift(tmp_path: Path) -> None:
    (tmp_path / "modules.json").write_text(json.dumps({"modules": {"workflows": {"enabled": True}}}), encoding="utf-8")
    wf = WorkflowDefinition(id="wf_1", name="Test", created_at="2026-11-30T10:00:00Z", updated_at="2026-11-30T10:00:00Z", nodes=[WorkflowNode(id="n1", kind="trigger", label="Start")], edges=[])
    wf_path = tmp_path / "workflows.json"
    store.save_workflows(WorkflowState(workflows=[wf]), wf_path)

    started = WorkspaceConfig(knowledge_dir="kb", active_dirs=["kb"], strict_local_only=False)
    live = {"cfg": started}
    model = TutorConfig(provider="builtin", model="compact-qwen35-4b")

    assert approvals.can_dispatch(wf, wf_path, started, lambda: live["cfg"], model, tmp_path) is True
    live["cfg"] = WorkspaceConfig(knowledge_dir="kb", active_dirs=["kb"], strict_local_only=True)
    assert approvals.can_dispatch(wf, wf_path, started, lambda: live["cfg"], model, tmp_path) is False


def test_p1_workflow_web_pilot_read_respects_admin_policy(tmp_path: Path) -> None:
    node = WorkflowNode(id="n1", kind="web_pilot_read", label="Read", config={"url": "https://example.com"})
    unlocked = WorkspaceConfig(knowledge_dir="kb", strict_local_only=False)

    (tmp_path / "policy.json").write_text(json.dumps({"enforce_local_only": True}), encoding="utf-8")
    with pytest.raises(ValueError, match="Local-Only"):
        asyncio.run(extra_nodes.execute_extra_node(node, "", "", unlocked, {}, tmp_path))

    (tmp_path / "policy.json").write_text(json.dumps({"disabled_modules": ["browser_pilot"]}), encoding="utf-8")
    with pytest.raises(ValueError, match="organization policy"):
        asyncio.run(extra_nodes.execute_extra_node(node, "", "", unlocked, {}, tmp_path))
