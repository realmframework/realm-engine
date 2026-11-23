"""Per-area persistence, CRUD & starter templates for Calendar Scheduled Agent Routines."""

from __future__ import annotations

from pathlib import Path

from core.json_store import (
    area_store_path,
    load_model_json,
    new_id,
    save_model_json,
    utc_now,
)
from core.routine_contracts import (
    RoutineCreateBody,
    RoutineDefinition,
    RoutineRun,
    RoutinesState,
)
from core.schedule_engine import (
    format_schedule_label,
    next_scheduled_run,
    normalize_days,
)

MAX_ROUTINES = 40
MAX_RUN_HISTORY = 60


def routines_path(area: str, root: Path | None = None) -> Path:
    return area_store_path(area, "routines.json", root)


def load_routines(path: Path) -> RoutinesState:
    return load_model_json(path, RoutinesState, RoutinesState)


def save_routines(state: RoutinesState, path: Path) -> RoutinesState:
    return save_model_json(state, path, RoutinesState)


def starter_templates(now: str) -> list[RoutineDefinition]:
    return [
        RoutineDefinition(
            id="tpl_monday_kickoff",
            name="Monday Weekly Kickoff",
            agent_id="saga",
            prompt="Review my open Work Board tasks and recent notes, then produce a crisp 5-bullet priority plan for the week.",
            schedule_kind="weekly", schedule_time="07:00", schedule_days=[1],
            delivery_mode="briefing", include_workspace_rag=True, include_work_summary=True,
            created_at=now, updated_at=now,
        ),
        RoutineDefinition(
            id="tpl_daily_wrapup",
            name="Weekday Evening Wrap-Up",
            agent_id="saga",
            prompt="Summarize what moved forward today, flag any overdue or blocked work, and suggest one calm first step for tomorrow.",
            schedule_kind="weekdays", schedule_time="18:00", schedule_days=[1, 2, 3, 4, 5],
            delivery_mode="briefing", include_workspace_rag=False, include_work_summary=True,
            created_at=now, updated_at=now,
        ),
        RoutineDefinition(
            id="tpl_weekly_digest",
            name="Friday Knowledge Digest",
            agent_id="blomkvist",
            prompt="Synthesize key themes, decisions, and open questions across my workspace documents into a structured weekly digest note.",
            schedule_kind="weekly", schedule_time="16:00", schedule_days=[5],
            delivery_mode="both", include_workspace_rag=True, include_work_summary=False,
            created_at=now, updated_at=now,
        ),
    ]


def serialize_routine(r: RoutineDefinition) -> dict[str, object]:
    nxt = next_scheduled_run(
        r.schedule_kind, schedule_time=r.schedule_time,
        schedule_days=r.schedule_days, schedule_minutes=r.schedule_minutes,
    )
    return {
        **r.model_dump(),
        "schedule_label": format_schedule_label(r.schedule_kind, r.schedule_time, r.schedule_days, r.schedule_minutes),
        "next_run_iso": nxt.isoformat(timespec="minutes") if nxt else "",
    }


def add_routine(state: RoutinesState, body: RoutineCreateBody) -> tuple[RoutinesState, RoutineDefinition]:
    if len(state.routines) >= MAX_ROUTINES:
        raise ValueError(f"Maximum of {MAX_ROUTINES} routines per workspace reached.")
    now = utc_now()
    days = normalize_days(body.schedule_kind, body.schedule_days)
    item = RoutineDefinition.model_validate({
        **body.model_dump(),
        "id": new_id("rtn"),
        "name": body.name.strip() or "Scheduled Routine",
        "prompt": body.prompt.strip(),
        "schedule_days": days,
        "created_at": now,
        "updated_at": now,
    })
    return state.model_copy(update={"routines": [item, *state.routines]}), item


def update_routine(state: RoutinesState, routine_id: str, patch: dict[str, object]) -> tuple[RoutinesState, RoutineDefinition | None]:
    updated: RoutineDefinition | None = None
    items: list[RoutineDefinition] = []
    for r in state.routines:
        if r.id != routine_id:
            items.append(r)
            continue
        merged = {**r.model_dump(), **{k: v for k, v in patch.items() if v is not None}, "updated_at": utc_now()}
        cand = RoutineDefinition.model_validate(merged)
        cand = cand.model_copy(update={"schedule_days": normalize_days(cand.schedule_kind, cand.schedule_days)})
        updated = cand
        items.append(cand)
    return state.model_copy(update={"routines": items}), updated


def delete_routine(state: RoutinesState, routine_id: str) -> tuple[RoutinesState, bool]:
    kept = [r for r in state.routines if r.id != routine_id]
    return state.model_copy(update={"routines": kept}), len(kept) < len(state.routines)


def install_template(state: RoutinesState, template_id: str) -> tuple[RoutinesState, RoutineDefinition | None]:
    now = utc_now()
    tpl = next((t for t in starter_templates(now) if t.id == template_id), None)
    if tpl is None:
        return state, None
    if len(state.routines) >= MAX_ROUTINES:
        raise ValueError(f"Maximum of {MAX_ROUTINES} routines per workspace reached.")
    item = tpl.model_copy(update={"id": new_id("rtn"), "created_at": now, "updated_at": now})
    return state.model_copy(update={"routines": [item, *state.routines]}), item


def record_run(state: RoutinesState, run: RoutineRun, slot_key: str = "") -> RoutinesState:
    runs = [run, *[r for r in state.runs if r.run_id != run.run_id]][:MAX_RUN_HISTORY]
    routines = state.routines
    if slot_key:
        routines = [r.model_copy(update={"last_slot_key": slot_key}) if r.id == run.routine_id else r for r in routines]
    return state.model_copy(update={"routines": routines, "runs": runs})
