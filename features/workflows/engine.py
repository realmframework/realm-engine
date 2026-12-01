"""Async DAG executor with conditional branching, live SSE events, thread-safe cancel & scheduler."""

import asyncio
import threading
import time
from collections.abc import AsyncIterator, Callable
from pathlib import Path

from core import policy
from core import workflow_contracts as wc
from core.contracts import TutorConfig, WorkspaceConfig
from core.net_security import scrub_secrets
from features.workflows import approvals, extra_nodes, nodes, scheduler, store
from features.workflows.scheduler import (
    due_scheduled_workflows as due_scheduled_workflows,
)

ACTIVE_RUNS: dict[str, threading.Event] = {}


def cancel_run(run_id: str) -> bool:
    ev = ACTIVE_RUNS.get(run_id)
    if ev is None:
        return False
    ev.set()
    return True


def _edge_is_active(edge: wc.WorkflowEdge, active: set[str], conds: dict[str, bool]) -> bool:
    if edge.source not in active:
        return False
    if edge.source in conds and edge.branch in ("true", "false"):
        return conds[edge.source] is (edge.branch == "true")
    return True


async def run_workflow_stream(
    wf: wc.WorkflowDefinition, user_input: str, trigger_source: str, cfg: WorkspaceConfig,
    tutor_cfg: TutorConfig, api_key: str | None, callbacks: dict[str, object],
    root: Path | None = None, *, interactive_approval: bool = False,
    can_dispatch: Callable[[], bool] | None = None, get_config: Callable[[], WorkspaceConfig] | None = None,
) -> AsyncIterator[dict[str, object]]:
    """Execute workflow DAG, yielding live SSE dicts and ending with run_done/run_error."""
    ordered = store.topological_order(wf.nodes, wf.edges)
    run_id, cancel_ev, started_at = store.new_id("run"), threading.Event(), store.utc_now()
    ACTIVE_RUNS[run_id] = cancel_ev
    inc: dict[str, list[wc.WorkflowEdge]] = {}
    for edge in wf.edges:
        inc.setdefault(edge.target, []).append(edge)
    steps: list[wc.WorkflowStepResult] = []
    outputs: dict[str, str] = {}
    active_nodes: set[str] = set()
    conds: dict[str, bool] = {}
    status, err_msg = "completed", ""
    current_node = None
    try:
        yield {"event": "run_start", "run_id": run_id, "workflow_id": wf.id, "workflow_name": wf.name, "total_steps": len(ordered)}
        for node in ordered:
            current_node = node
            if cancel_ev.is_set():
                status = "cancelled"
                break
            parents = inc.get(node.id, [])
            if parents:
                live = [e for e in parents if _edge_is_active(e, active_nodes, conds)]
                if not live:
                    sr = wc.WorkflowStepResult(node_id=node.id, label=node.label, kind=node.kind, status="skipped", artifact_note="Branch not taken")
                    steps.append(sr)
                    yield {"event": "step_skipped", "run_id": run_id, "step": sr.model_dump()}
                    continue
                prev_text = "\n\n".join(outputs.get(e.source, "") for e in live if outputs.get(e.source, "")).strip()
            else:
                prev_text = user_input
            is_mcp = node.kind == "mcp_tool"
            gate = nodes.check_node_autonomy(node, root)
            challenge = None
            if gate is not None:
                reason = str(gate.get("reason") or "Player approval required.")
                waiting = wc.WorkflowStepResult(node_id=node.id, label=node.label, kind=node.kind, status="needs_approval", artifact_note=reason[:290])
                preview = ""
                if interactive_approval and trigger_source == "manual":
                    challenge, preview = approvals.prepare_step(run_id, cfg.knowledge_dir, node, user_input, prev_text, callbacks)
                try:
                    yield {"event": "approval_required", "run_id": run_id, "node_id": node.id, "label": node.label, "kind": node.kind, "gate": gate, "step": waiting.model_dump(), "approval": {"token": challenge.token, "node_id": node.id, "preview": preview} if challenge else None}
                    accepted = challenge is not None and await approvals.wait(run_id, cancel_ev)
                finally:
                    if challenge is not None:
                        approvals.discard(run_id)
                if not accepted or policy.is_module_policy_disabled("workflows", root):
                    status, err_msg = ("cancelled" if cancel_ev.is_set() else "needs_approval"), reason
                    steps.append(waiting)
                    break
            yield {"event": "step_start", "run_id": run_id, "node_id": node.id, "label": node.label, "kind": node.kind}
            t0 = time.monotonic()
            if cancel_ev.is_set():
                status = "cancelled"
                break
            if can_dispatch is not None and not can_dispatch():
                raise ValueError("The workflow, workspace, or permissions changed. Review it before running again.")
            if is_mcp and challenge is not None:
                out_text, note, cond_val = await extra_nodes.execute_reviewed_mcp(challenge, callbacks, cancel_ev.is_set, root=root)
            else:
                live_cfg = get_config() if get_config is not None else cfg
                out_text, note, cond_val = await nodes.execute_node(node, user_input, prev_text, live_cfg, tutor_cfg, api_key, cancel_ev, callbacks, root)
            ms = max(0, int((time.monotonic() - t0) * 1000))
            outputs[node.id] = out_text
            active_nodes.add(node.id)
            if cond_val is not None:
                conds[node.id] = cond_val
            sr = wc.WorkflowStepResult(node_id=node.id, label=node.label, kind=node.kind, status="completed", output_preview=out_text[:1000], artifact_note=note[:290], duration_ms=ms)
            steps.append(sr)
            yield {"event": "step_done", "run_id": run_id, "step": sr.model_dump()}
    except asyncio.CancelledError:
        status = "cancelled"
    except Exception as exc:
        status, err_msg = "failed", scrub_secrets(str(exc))[:580]
        if current_node is not None:
            step = wc.WorkflowStepResult(node_id=current_node.id, label=current_node.label, kind=current_node.kind, status="failed", artifact_note=err_msg[:290])
            steps.append(step)
            yield {"event": "step_failed", "run_id": run_id, "step": step.model_dump()}
        yield {"event": "run_error", "run_id": run_id, "error": err_msg}
    finally:
        ACTIVE_RUNS.pop(run_id, None)
    run = wc.WorkflowRun.model_validate({
        "run_id": run_id, "workflow_id": wf.id, "workflow_name": wf.name, "trigger_source": trigger_source,
        "status": status, "started_at": started_at, "finished_at": store.utc_now(),
        "steps": [s.model_dump() for s in steps], "error": err_msg,
    })
    yield {"event": "run_done", "run": run.model_dump()}


async def run_workflow_silent(
    wf: wc.WorkflowDefinition, user_input: str, trigger_source: str, cfg: WorkspaceConfig,
    tutor_cfg: TutorConfig, callbacks: dict[str, object], save_run: Callable[[wc.WorkflowRun], None], root: Path | None = None,
) -> wc.WorkflowRun | None:
    """Execute a scheduled workflow without interactive user consent."""
    if pending := scheduler.review_before_run(wf, root):
        await asyncio.to_thread(save_run, pending)
        return pending
    final_run: wc.WorkflowRun | None = None
    async for ev in run_workflow_stream(wf, user_input, trigger_source, cfg, tutor_cfg, None, callbacks, root):
        if ev.get("event") == "run_done" and isinstance(ev.get("run"), dict):
            final_run = wc.WorkflowRun.model_validate(ev["run"])
            await asyncio.to_thread(save_run, final_run)
    return final_run


async def tick_scheduled_workflows(cfg: WorkspaceConfig, callbacks: dict[str, object], root: Path | None = None) -> int:
    """Run any locally scheduled workflows that are due for the active workspace."""
    return await scheduler.tick_scheduled_workflows(cfg, callbacks, run_workflow_silent, root)
