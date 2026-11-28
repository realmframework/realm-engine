"""Tests verifying REALM v2.0 Autonomy Tier enforcement on Workflow DAG execution."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

from core import autonomy
from core.contracts import TutorConfig, WorkspaceConfig
from core.workflow_contracts import (
    WorkflowDefinition,
    WorkflowEdge,
    WorkflowNode,
    WorkflowRun,
)
from features.workflows import approvals, engine


def _sample_wf() -> WorkflowDefinition:
    return WorkflowDefinition(
        id="wf_aut", name="Autonomy Pipeline", description="", enabled=True, trigger_kind="manual",
        schedule_minutes=0, created_at="2026-11-23T10:00:00Z", updated_at="2026-11-23T10:00:00Z",
        nodes=[
            WorkflowNode(id="n1", kind="trigger", label="Start", x=40, y=60, config={}),
            WorkflowNode(id="n2", kind="vault_search", label="Search", x=220, y=60, config={"query": "specs"}),
            WorkflowNode(id="n3", kind="save_guide", label="Save Note", x=420, y=60, config={"title": "Out"}),
        ],
        edges=[
            WorkflowEdge(id="e1", source="n1", target="n2"),
            WorkflowEdge(id="e2", source="n2", target="n3"),
        ],
    )


async def _collect(wf: WorkflowDefinition, root: Path, *, approve: bool, saves: list[str]) -> list[dict[str, object]]:
    cbs: dict[str, object] = {
        "vault_search": lambda q, _k: f"Found passages for {q}",
        "save_guide": lambda title, _body, _sub: saves.append(title) or f"{title}.md",
    }
    cfg = WorkspaceConfig(knowledge_dir="kb", strict_local_only=True)
    tcfg = TutorConfig(provider="ollama", model="qwen3:8b")
    events: list[dict[str, object]] = []
    async for event in engine.run_workflow_stream(wf, "Go", "manual", cfg, tcfg, None, cbs, root=root, interactive_approval=approve):
        if approve and event["event"] == "approval_required":
            challenge = event["approval"]
            assert isinstance(challenge, dict)
            assert approvals.approve(str(event["run_id"]), "kb", str(challenge["token"]))
        events.append(event)
    return events


def test_workflow_pauses_on_tier2_under_tier1_only_while_reads_run_and_resumes_when_approved(tmp_path: Path) -> None:
    autonomy.apply_autonomy_patch(tmp_path, scope="workspace", new_ceiling="tier_1_only")
    saves: list[str] = []
    evts = asyncio.run(_collect(_sample_wf(), tmp_path, approve=False, saves=saves))

    # Read nodes (trigger + vault_search) completed; mutating save_guide paused with approval_required & ZERO writes!
    done_ids = [step["node_id"] for ev in evts if ev["event"] == "step_done" and isinstance((step := ev.get("step")), dict)]
    assert done_ids == ["n1", "n2"]
    appr = [ev for ev in evts if ev["event"] == "approval_required"]
    assert len(appr) == 1 and appr[0]["node_id"] == "n3"
    assert saves == []
    run_done = [ev["run"] for ev in evts if ev["event"] == "run_done"][0]
    assert isinstance(run_done, dict) and run_done["status"] == "needs_approval"

    # Explicit Player approval runs the full pipeline cleanly
    evts_ok = asyncio.run(_collect(_sample_wf(), tmp_path, approve=True, saves=saves))
    assert saves == ["Out"]
    run_ok = [ev["run"] for ev in evts_ok if ev["event"] == "run_done"][0]
    assert isinstance(run_ok, dict) and run_ok["status"] == "completed"


def test_scheduled_approval_holds_all_steps_before_execution(tmp_path: Path) -> None:
    autonomy.apply_autonomy_patch(tmp_path, scope="workspace", new_ceiling="tier_1_only")
    cfg = WorkspaceConfig(knowledge_dir="kb")
    calls: list[str] = []
    saved: list[WorkflowRun] = []
    cbs: dict[str, object] = {"vault_search": lambda query, _limit: calls.append(query)}
    result = asyncio.run(engine.run_workflow_silent(_sample_wf(), "Go", "schedule", cfg, TutorConfig(), cbs, saved.append, tmp_path))
    assert result is not None and result.status == "needs_approval"
    assert [step.node_id for step in result.steps] == ["n3"]
    assert saved == [result] and not calls


def test_mcp_approval_continues_only_the_reviewed_workflow_call(tmp_path: Path) -> None:
    action = WorkflowNode(
        id="mcp", kind="mcp_tool", label="Record note",
        config={"server_id": "notes", "tool_name": "record", "arguments_json": '{"title":"{{input}}"}'},
    )
    wf = _sample_wf().model_copy(update={"nodes": [action], "edges": []})
    cfg = WorkspaceConfig(knowledge_dir="kb")
    title = 'April "draft"'
    calls: list[tuple[str, str, dict[str, object]]] = []
    cbs: dict[str, object] = {"mcp_tool": lambda s, t, a: calls.append((s, t, a)) or "Saved"}

    async def check() -> None:
        legacy = engine.run_workflow_stream(wf, title, "manual", cfg, TutorConfig(), None, cbs, tmp_path)
        assert [ev["event"] async for ev in legacy] == ["run_start", "approval_required", "run_done"]
        assert not calls

        stream = engine.run_workflow_stream(wf, title, "manual", cfg, TutorConfig(), None, cbs, tmp_path, interactive_approval=True)
        assert (await anext(stream))["event"] == "run_start"
        review = await anext(stream)
        approval = review["approval"]
        assert isinstance(approval, dict)
        preview = json.loads(approval["preview"])
        assert preview["server"] == "notes" and preview["tool"] == "record"
        assert preview["arguments"] == {"title": title} and not calls
        run_id, token = str(review["run_id"]), str(approval["token"])
        assert not approvals.approve(run_id, "other", token)
        assert not approvals.approve(run_id, "kb", "another-token")
        assert approvals.approve(run_id, "kb", token)
        assert not approvals.approve(run_id, "kb", token)
        assert [ev["event"] async for ev in stream] == ["step_start", "step_done", "run_done"]
        assert calls == [("notes", "record", {"title": title})]

        cancelled = engine.run_workflow_stream(wf, title, "manual", cfg, TutorConfig(), None, cbs, tmp_path, interactive_approval=True)
        await anext(cancelled)
        waiting = await anext(cancelled)
        assert isinstance(next_approval := waiting["approval"], dict)
        run_id = str(waiting["run_id"])
        assert approvals.approve(run_id, "kb", str(next_approval["token"]))
        assert (await anext(cancelled))["event"] == "step_start"
        assert engine.cancel_run(run_id)
        assert [ev["event"] async for ev in cancelled] == ["run_done"]
        assert len(calls) == 1

    asyncio.run(check())
