"""Workflow Studio DAG branching test for the System One Decision Gate node."""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from core import decision_models
from core import workflow_contracts as wc
from core.contracts import TutorConfig, WorkspaceConfig
from features.workflows import engine


def test_workflow_decision_gate_routes_true_and_skips_false(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        decision_models,
        "run_decision",
        lambda state, instr, **_kw: {
            "provider": "typesafe",
            "model": "jev-latest",
            "kind": "choice",
            "answer": "urgent",
            "confidence": 0.96,
            "probabilities": {"urgent": 0.96, "normal": 0.04},
            "passed": "outage" in state.lower(),
            "latency_ms": 112,
            "usage": {},
        },
    )
    wf = wc.WorkflowDefinition(
        id="wf_dec",
        name="Decision Router Test",
        created_at="2026-11-24T00:00:00Z",
        updated_at="2026-11-24T00:00:00Z",
        nodes=[
            wc.WorkflowNode(id="n1", kind="trigger", label="Start"),
            wc.WorkflowNode(
                id="n2",
                kind="decision",
                label="Triage",
                config={"decision_kind": "choice", "instructions": "Urgency?", "options": "urgent, normal", "match_value": "urgent"},
            ),
            wc.WorkflowNode(id="n3", kind="log_impact", label="Escalate"),
            wc.WorkflowNode(id="n4", kind="log_impact", label="Archive"),
        ],
        edges=[
            wc.WorkflowEdge(id="e1", source="n1", target="n2", branch="default"),
            wc.WorkflowEdge(id="e2", source="n2", target="n3", branch="true"),
            wc.WorkflowEdge(id="e3", source="n2", target="n4", branch="false"),
        ],
    )

    async def _collect() -> list[dict[str, object]]:
        return [
            ev
            async for ev in engine.run_workflow_stream(
                wf, "Production outage on checkout", "manual", WorkspaceConfig(), TutorConfig(), None, {}, root=tmp_path
            )
        ]

    events = asyncio.run(_collect())
    done = next(ev for ev in events if ev.get("event") == "run_done")
    steps = {s["node_id"]: s["status"] for s in done["run"]["steps"]}  # type: ignore[index]
    assert steps == {"n1": "completed", "n2": "completed", "n3": "completed", "n4": "skipped"}
