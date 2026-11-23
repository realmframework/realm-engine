"""Execution engine, Pre-Flight Action Plan & calendar ticker for Scheduled Agent Routines."""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from core import (
    agent_personas,
    ai_stream,
    audit_log,
    autonomy_rules,
    briefings,
    person_card,
    policy,
)
from core import routine_contracts as rc
from core.contracts import WorkspaceConfig
from core.json_store import area_store_path, new_id, store_lock, today_iso, utc_now
from core.schedule_engine import latest_due_slot
from features.routines import store


def _work_snapshot(root: Path, area: str) -> str:
    try:
        bp = area_store_path(area, "work_board.json", root)
        raw = json.loads(bp.read_text(encoding="utf-8")) if bp.is_file() and not bp.is_symlink() else {}
    except (OSError, ValueError):
        return ""
    tasks = [t for t in (raw.get("tasks") or []) if isinstance(t, dict) and t.get("column_id") != "done"]
    if not tasks:
        return ""
    lines = [f"- [{t.get('priority', 'medium')}] {t.get('title', '')} (due: {t.get('due_date') or 'none'})" for t in tasks[:12]]
    return "Open Work Board Tasks:\n" + "\n".join(lines)


def _routine_action_tier(routine: rc.RoutineDefinition, is_local: bool) -> tuple[str, str]:
    if routine.delivery_mode in {"codex_note", "both"}:
        return "tier_2", "Save generated routine artifact note into workspace Codex"
    if not is_local:
        return "tier_2", "Run routine using an external cloud AI model"
    return "tier_1", "Read local workspace context and deliver Briefing summary"


def build_routine_plan(root: Path, cfg: WorkspaceConfig, routine: rc.RoutineDefinition) -> rc.ActionPlanPreview:
    """Generate a human-readable Pre-Flight Action Plan before running a routine."""
    provider, model = ai_stream.resolve_background_provider(cfg, routine.preferred_provider, routine.preferred_model, allow_cloud=routine.allow_cloud)
    is_local = ai_stream.is_local_model_call(cfg, provider, model)
    agent = agent_personas.get_agent(root, routine.agent_id, saga_name_override=cfg.agent_name)
    vis, withheld = person_card.resolve_visible_facets(person_card.load_person_card(root), agent_id=agent.id, realm_class=agent.realm_class, is_local_model=is_local)
    tier, tier_desc = _routine_action_tier(routine, is_local)
    needs_appr = bool(autonomy_rules.check_action_gate(root, tier, agent_id=agent.id).get("needs_approval"))  # type: ignore[arg-type]
    steps: list[rc.ActionPlanStep] = []
    if routine.include_workspace_rag:
        steps.append(rc.ActionPlanStep(label="Search Workspace Codex", detail="Retrieve top matching notes for routine prompt", tier="tier_1"))
    if routine.include_work_summary:
        steps.append(rc.ActionPlanStep(label="Inspect Work Board", detail="Read open tasks & deadlines (read-only)", tier="tier_1"))
    steps.append(rc.ActionPlanStep(label=f"Ask {agent.name} ({provider})", detail=f"Model: {model or 'auto'} · {'Local' if is_local else 'Cloud'}", tier="tier_1" if is_local else "tier_2", needs_approval=not is_local and needs_appr))
    steps.append(rc.ActionPlanStep(label="Deliver Output", detail=tier_desc, tier="tier_2" if routine.delivery_mode != "briefing" else "tier_1", needs_approval=needs_appr))
    return rc.ActionPlanPreview(target_id=routine.id, target_name=routine.name, agent_id=agent.id, agent_name=agent.name, realm_class=agent.realm_class, provider=provider, is_local_model=is_local, visible_facets=[f.title for f in vis], withheld_facets=[f.title for f in withheld], needs_approval=needs_appr, steps=steps)


async def run_routine(root: Path, area: str, cfg: WorkspaceConfig, routine: rc.RoutineDefinition, *, stream_messages: ai_stream.StreamMessagesFn, search_fn: Callable[[str], str] | None = None, save_note_fn: Callable[[str, str], str] | None = None, approved: bool = False, trigger_source: str = "manual", slot_key: str = "") -> dict[str, object]:
    """Execute a Scheduled Agent Routine with Autonomy gates, Person Card privacy & Briefings delivery."""
    if policy.load_admin_policy(root).disable_scheduled_routines:
        audit_log.record_audit_event(root, "policy_block", area=area, detail=f"Blocked routine '{routine.name}' (policy)")
        raise PermissionError("Scheduled routines are disabled by your organization policy (policy.json).")
    plan = build_routine_plan(root, cfg, routine)
    provider, model = ai_stream.resolve_background_provider(cfg, routine.preferred_provider, routine.preferred_model, allow_cloud=routine.allow_cloud)
    ai_stream.require_local_policy(cfg, provider, model)
    started_at, t0, run_id = utc_now(), time.perf_counter(), new_id("rrun")
    if plan.needs_approval and not approved:
        run = rc.RoutineRun(run_id=run_id, routine_id=routine.id, routine_name=routine.name, agent_id=routine.agent_id, trigger_source=trigger_source, slot_key=slot_key, status="needs_approval", provider=provider, model=model, summary="Paused awaiting your approval before delivering output.", started_at=started_at, finished_at=utc_now())
        _persist_run(root, area, run, slot_key)
        briefings.push_briefing(root, title=f"Approval needed: {routine.name}", summary=f"{plan.agent_name} prepared to run ({plan.steps[-1].detail}). Review and approve to continue.", realm_class=plan.realm_class or "warrior", severity="attention", dedupe_key=f"routine_appr:{routine.id}:{slot_key or today_iso()}", action_kind="approve_routine", action_label="Approve & Run", action_payload=routine.id)
        return {"needs_approval": True, "plan": plan.model_dump(), "run": run.model_dump()}
    agent, persona_prompt = agent_personas.active_persona_prompt(root, routine.agent_id, cfg.agent_name, area=area, query=routine.prompt, is_local_model=plan.is_local_model)
    ctx_parts = [p for p in (search_fn(routine.prompt) if routine.include_workspace_rag and search_fn else "", _work_snapshot(root, area) if routine.include_work_summary else "") if p]
    user_msg = routine.prompt + (("\n\n[WORKSPACE CONTEXT]\n" + "\n\n".join(ctx_parts)) if ctx_parts else "")
    tcfg = ai_stream.build_workspace_tutor_config(cfg, provider, model, temperature=0.2)
    try:
        answer = (await ai_stream.collect_stream_text(stream_messages, [{"role": "system", "content": persona_prompt}, {"role": "user", "content": user_msg}], tcfg, max_tokens=1400)).strip()
        if not answer:
            raise ValueError("AI provider returned an empty response.")
    except Exception as exc:
        run = rc.RoutineRun(run_id=run_id, routine_id=routine.id, routine_name=routine.name, agent_id=agent.id, trigger_source=trigger_source, slot_key=slot_key, status="failed", provider=provider, model=model, error=str(exc)[:380], started_at=started_at, finished_at=utc_now(), duration_ms=max(1, int((time.perf_counter() - t0) * 1000)))
        _persist_run(root, area, run, slot_key)
        return {"needs_approval": False, "plan": plan.model_dump(), "run": run.model_dump()}
    artifact_path = ""
    if routine.delivery_mode in {"codex_note", "both"} and save_note_fn is not None:
        artifact_path = save_note_fn(f"{today_iso()} - {routine.name}", f"# {routine.name}\n\n_Agent: {agent.name} · Scheduled Routine_\n\n{answer}\n")
    if routine.delivery_mode in {"briefing", "both"}:
        briefings.push_briefing(root, title=f"{routine.name} ({agent.name})", summary=answer[:460], realm_class=agent.realm_class or "mage", severity="info", dedupe_key=f"routine_done:{routine.id}:{slot_key or run_id}", action_kind="open_note" if artifact_path else "chat_agent", action_label="Open Note in Codex" if artifact_path else f"Chat with {agent.name}", action_payload=artifact_path or agent.id)
    run = rc.RoutineRun(run_id=run_id, routine_id=routine.id, routine_name=routine.name, agent_id=agent.id, trigger_source=trigger_source, slot_key=slot_key, status="completed", provider=provider, model=model, summary=answer[:1000], artifact_path=artifact_path, started_at=started_at, finished_at=utc_now(), duration_ms=max(1, int((time.perf_counter() - t0) * 1000)))
    _persist_run(root, area, run, slot_key)
    audit_log.record_audit_event(root, "routine_approval" if approved else "routine_run", area=area, actor=agent.id, provider=provider, model=model, external_egress=not plan.is_local_model, detail=f"{routine.name} ({trigger_source}) -> {routine.delivery_mode}")
    return {"needs_approval": False, "plan": plan.model_dump(), "run": run.model_dump()}


def _persist_run(root: Path, area: str, run: rc.RoutineRun, slot_key: str) -> None:
    with store_lock(path := store.routines_path(area, root)):
        store.save_routines(store.record_run(store.load_routines(path), run, slot_key=slot_key), path)


async def tick_scheduled_routines(cfg: WorkspaceConfig, stream_messages: ai_stream.StreamMessagesFn, *, search_fn: Callable[[str], str] | None = None, save_note_fn: Callable[[str, str], str] | None = None, root: Path | None = None, now: datetime | None = None) -> int:
    """Evaluate all enabled routines for the active workspace and execute due calendar slots."""
    base = root or Path(".")
    if not cfg.knowledge_dir or policy.load_admin_policy(base).disable_scheduled_routines:
        return 0
    with store_lock(path := store.routines_path(cfg.knowledge_dir, base)):
        st = store.load_routines(path)
    last_by_id = {r.routine_id: r.started_at for r in reversed(st.runs)}
    fired = 0
    for r in st.routines:
        if not r.enabled:
            continue
        try:
            last_dt = datetime.fromisoformat(last_by_id[r.id]) if r.id in last_by_id else None
        except ValueError:
            last_dt = None
        if not (slot := latest_due_slot(r.schedule_kind, schedule_time=r.schedule_time, schedule_days=r.schedule_days, schedule_minutes=r.schedule_minutes, catch_up_missed=r.catch_up_missed, last_slot_key=r.last_slot_key, last_run_at=last_dt, now=now)):
            continue
        try:
            await run_routine(base, cfg.knowledge_dir, cfg, r, stream_messages=stream_messages, search_fn=search_fn, save_note_fn=save_note_fn, approved=False, trigger_source="schedule", slot_key=slot)
            fired += 1
        except (PermissionError, ValueError):
            continue
    return fired
