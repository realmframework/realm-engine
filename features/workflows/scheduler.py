"""Calendar schedule evaluation, background ticker & Briefing notifications for Workflows."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import datetime
from pathlib import Path

from core import audit_log, briefings, policy, schedule_engine
from core import workflow_contracts as wc
from core.ai_stream import build_workspace_tutor_config, resolve_background_provider
from core.contracts import TutorConfig, WorkspaceConfig
from core.json_store import store_lock
from core.module_state import is_module_enabled
from core.runtime import data_root
from features.workflows import nodes, store

SilentRunner = Callable[
    [wc.WorkflowDefinition, str, str, WorkspaceConfig, TutorConfig, dict[str, object], Callable[[wc.WorkflowRun], None], Path | None],
    Awaitable[wc.WorkflowRun | None],
]


def _last_runs_map(runs: list[wc.WorkflowRun]) -> dict[str, datetime]:
    out: dict[str, datetime] = {}
    for run in runs:
        if run.workflow_id not in out:
            try:
                out[run.workflow_id] = datetime.fromisoformat(run.started_at)
            except ValueError:
                continue
    return out


def _due_slot(wf: wc.WorkflowDefinition, last_by_wf: dict[str, datetime], now: datetime | None) -> str | None:
    if not wf.enabled or wf.trigger_kind != "schedule":
        return None
    if wf.schedule_kind == "interval" and wf.schedule_minutes < 5:
        return None
    return schedule_engine.latest_due_slot(
        wf.schedule_kind, schedule_time=wf.schedule_time, schedule_days=wf.schedule_days,
        schedule_minutes=wf.schedule_minutes, catch_up_missed=wf.catch_up_missed,
        last_slot_key=wf.last_slot_key, last_run_at=last_by_wf.get(wf.id), now=now,
    )


def due_scheduled_workflows(
    workflows: list[wc.WorkflowDefinition], runs: list[wc.WorkflowRun], now: datetime | None = None
) -> list[wc.WorkflowDefinition]:
    """Return enabled scheduled workflows whose calendar slot or interval is due."""
    last_by_wf = _last_runs_map(runs)
    return [wf for wf in workflows if _due_slot(wf, last_by_wf, now) is not None]


def review_before_run(wf: wc.WorkflowDefinition, root: Path | None) -> wc.WorkflowRun | None:
    """Hold interactive schedules before any step can write or spend resources."""
    for node in store.topological_order(wf.nodes, wf.edges):
        if gate := nodes.check_node_autonomy(node, root):
            now = store.utc_now()
            reason = str(gate.get("reason") or "This step requires approval.")
            step = wc.WorkflowStepResult(node_id=node.id, label=node.label, kind=node.kind, status="needs_approval", artifact_note=reason[:290])
            return wc.WorkflowRun(run_id=store.new_id("run"), workflow_id=wf.id, workflow_name=wf.name, trigger_source="schedule", status="needs_approval", started_at=now, finished_at=now, steps=[step], error=reason[:580])
    return None


def _notify_workflow_run(
    root: Path, area: str, wf: wc.WorkflowDefinition, run: wc.WorkflowRun, slot: str, prov: str, model: str
) -> None:
    audit_log.record_audit_event(root, "workflow_scheduled_run", area=area, provider=prov, model=model, detail=f"{wf.name}: {run.status} ({slot})")
    if run.status == "needs_approval":
        briefings.push_briefing(
            root, title=f"Workflow needs review: {wf.name}",
            summary=run.error or "Review the workflow and start it manually to approve each gated step.",
            realm_class="warrior", severity="attention", dedupe_key=f"wf_appr:{wf.id}:{slot}",
            action_kind="approve_workflow", action_label="Review Workflow", action_payload=wf.id,
        )
    elif run.status == "completed":
        tail = run.steps[-1].output_preview if run.steps else "Workflow finished."
        briefings.push_briefing(
            root, title=f"Scheduled workflow: {wf.name}", summary=tail[:460] or "Workflow finished.",
            realm_class="warrior", severity="info", dedupe_key=f"wf_done:{wf.id}:{slot}",
            action_kind="open_workflows", action_label="Open Workflows", action_payload=wf.id,
        )


async def tick_scheduled_workflows(
    cfg: WorkspaceConfig, callbacks: dict[str, object], run_silent: SilentRunner, root: Path | None = None
) -> int:
    """Run any locally scheduled workflows that are due for the active workspace."""
    base = root or data_root()
    if not cfg.knowledge_dir or not _can_start_scheduled(base):
        return 0
    path = store.workflows_path(cfg.knowledge_dir, base)
    with store_lock(path):
        st = store.load_workflows(path)
    last_by_wf = _last_runs_map(st.runs)
    due_pairs = [(wf, slot) for wf in st.workflows if (slot := _due_slot(wf, last_by_wf, None))]
    prov, model = resolve_background_provider(cfg)
    tcfg = build_workspace_tutor_config(cfg, prov, model, temperature=0.2)
    started = 0
    for wf, slot in due_pairs:
        if not _can_start_scheduled(base):
            break
        res = await run_silent(wf, wf.name, "schedule", cfg, tcfg, callbacks, lambda run, s=slot: store.save_run(path, run, s), base)
        started += 1
        if res is not None:
            _notify_workflow_run(base, cfg.knowledge_dir, wf, res, slot, prov, model)
    return started


def _can_start_scheduled(root: Path) -> bool:
    return not policy.load_admin_policy(root).disable_scheduled_routines and is_module_enabled(root, "workflows")
