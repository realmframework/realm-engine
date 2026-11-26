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
from core.runtime import data_root
from features.workflows import store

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


def _save_locked(path: Path, run: wc.WorkflowRun, slot_key: str = "") -> None:
    with store_lock(path):
        store.save_workflows(store.record_run(store.load_workflows(path), run, slot_key=slot_key), path)


def _notify_workflow_run(
    root: Path, area: str, wf: wc.WorkflowDefinition, run: wc.WorkflowRun, slot: str, prov: str, model: str
) -> None:
    audit_log.record_audit_event(root, "workflow_scheduled_run", area=area, provider=prov, model=model, detail=f"{wf.name}: {run.status} ({slot})")
    if run.status == "needs_approval":
        briefings.push_briefing(
            root, title=f"Workflow paused: {wf.name}",
            summary=run.error or "A workflow step requires your REALM Tier 3 approval before continuing.",
            realm_class="warrior", severity="attention", dedupe_key=f"wf_appr:{wf.id}:{slot}",
            action_kind="approve_workflow", action_label="Approve & Resume", action_payload=wf.id,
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
    admin = policy.load_admin_policy(base)
    if admin.disable_scheduled_routines or (admin.active and "workflows" in admin.disabled_modules):
        return 0
    path = store.workflows_path(cfg.knowledge_dir, base)
    with store_lock(path):
        st = store.load_workflows(path)
    last_by_wf = _last_runs_map(st.runs)
    due_pairs = [(wf, slot) for wf in st.workflows if (slot := _due_slot(wf, last_by_wf, None))]
    prov, model = resolve_background_provider(cfg)
    tcfg = build_workspace_tutor_config(cfg, prov, model, temperature=0.2)
    for wf, slot in due_pairs:
        res = await run_silent(wf, wf.name, "schedule", cfg, tcfg, callbacks, lambda run, s=slot: _save_locked(path, run, s), base)
        if res is not None:
            _notify_workflow_run(base, cfg.knowledge_dir, wf, res, slot, prov, model)
    return len(due_pairs)
