"""Workspace-scoped Requirements Engineering persistence, traceability & Work Board task push."""

from __future__ import annotations

from pathlib import Path

from core import json_store as js
from core import req_contracts as rc
from core.work_contracts import PriorityLevel, WorkBoardState, WorkTask
from features.requirements import exporters, linter

_MOSCOW_TO_TASK_PRIO: dict[str, PriorityLevel] = {"must": "high", "should": "medium", "could": "low", "wont": "low"}


def req_store_path(root: Path, area: str) -> Path:
    return js.area_store_path(area or "knowledge_base", "requirements.json", root)
def load_state(root: Path, area: str) -> rc.RequirementsState:
    path = req_store_path(root, area)
    with js.store_lock(path):
        return js.load_model_json(path, rc.RequirementsState, rc.RequirementsState)
def _save_state(root: Path, area: str, state: rc.RequirementsState) -> rc.RequirementsState:
    path = req_store_path(root, area)
    with js.store_lock(path):
        path.parent.mkdir(parents=True, exist_ok=True)
        return js.save_model_json(state, path, rc.RequirementsState)
def _traceability_stats(state: rc.RequirementsState) -> dict[str, object]:
    ne = [it for it in state.items if it.kind != "epic" and it.status != "deprecated"]
    n = max(1, len(ne))
    return {
        "total": len(state.items), "active_non_epics": len(ne),
        "with_acceptance_pct": round(100 * sum(1 for i in ne if i.acceptance) / n) if ne else 0,
        "with_tasks_pct": round(100 * sum(1 for i in ne if i.linked_tasks) / n) if ne else 0,
        "with_tests_pct": round(100 * sum(1 for i in ne if i.test_ref.strip()) / n) if ne else 0,
        "moscow": {p: sum(1 for i in state.items if i.priority == p and i.status != "deprecated") for p in ("must", "should", "could", "wont")},
    }
def get_overview(root: Path, area: str) -> dict[str, object]:
    safe_area = area or "knowledge_base"
    state = load_state(root, safe_area)
    lint = linter.lint_catalog(state)
    return {
        "area": safe_area, "project_vision": state.project_vision,
        "items": [it.model_dump() for it in state.items],
        "baselines": [b.model_dump() for b in state.baselines],
        "latest_diff": exporters.compute_baseline_diff(state, state.baselines[0]) if state.baselines else None,
        "lint": lint, "stats": _traceability_stats(state),
        "srs_md": exporters.build_srs_markdown(state, safe_area, lint),
    }


def upsert_requirement(root: Path, area: str, req: rc.RequirementUpsertRequest) -> dict[str, object]:
    path = req_store_path(root, area)
    with js.store_lock(path):
        state = js.load_model_json(path, rc.RequirementsState, rc.RequirementsState)
        now = js.utc_now()
        prev = next((it for it in state.items if req.id and it.id == req.id.strip().upper()), None)
        rid = prev.id if prev else f"REQ-{state.next_seq:03d}"
        if prev is None:
            state.next_seq += 1
        ac_list = [
            rc.AcceptanceCriterion(id=js.new_id("ac"), scenario=a.scenario.strip(), given=a.given.strip(), when=a.when.strip(), then=a.then.strip())
            for a in req.acceptance[:20]
        ]
        item = rc.RequirementItem(
            id=rid, title=req.title.strip(), kind=req.kind, priority=req.priority, status=req.status,
            statement=req.statement.strip(), rationale=req.rationale.strip(), stakeholder=req.stakeholder.strip(),
            parent_id=req.parent_id.strip().upper()[:20], acceptance=ac_list,
            linked_docs=[d.strip() for d in req.linked_docs if d.strip()][:20],
            linked_tasks=prev.linked_tasks if prev else [],
            test_ref=req.test_ref.strip(), tags=[t.strip() for t in req.tags if t.strip()][:16],
            created_at=prev.created_at if prev else now, updated_at=now,
        )
        state.items = [item if it.id == rid else it for it in state.items] if prev else [item, *state.items][:500]
        _save_state(root, area, state)
    return {"item": item.model_dump(), "overview": get_overview(root, area)}
def patch_status(root: Path, area: str, req_id: str, status: rc.ReqStatus) -> dict[str, object]:
    path = req_store_path(root, area)
    with js.store_lock(path):
        state = js.load_model_json(path, rc.RequirementsState, rc.RequirementsState)
        if not any(it.id == req_id for it in state.items):
            raise KeyError(f"Requirement not found: {req_id}")
        now = js.utc_now()
        state.items = [it.model_copy(update={"status": status, "updated_at": now}) if it.id == req_id else it for it in state.items]
        _save_state(root, area, state)
    return get_overview(root, area)
def delete_requirement(root: Path, area: str, req_id: str) -> dict[str, object]:
    path = req_store_path(root, area)
    with js.store_lock(path):
        state = js.load_model_json(path, rc.RequirementsState, rc.RequirementsState)
        if not any(it.id == req_id for it in state.items):
            raise KeyError(f"Requirement not found: {req_id}")
        state.items = [it for it in state.items if it.id != req_id]
        _save_state(root, area, state)
    return get_overview(root, area)
def update_vision(root: Path, area: str, vision: str) -> dict[str, object]:
    path = req_store_path(root, area)
    with js.store_lock(path):
        state = js.load_model_json(path, rc.RequirementsState, rc.RequirementsState)
        state.project_vision = vision.strip()[:2000]
        _save_state(root, area, state)
    return get_overview(root, area)
def create_baseline(root: Path, area: str, req: rc.BaselineCreateRequest) -> dict[str, object]:
    path = req_store_path(root, area)
    with js.store_lock(path):
        state = js.load_model_json(path, rc.RequirementsState, rc.RequirementsState)
        snap = [rc.BaselineEntry(id=it.id, title=it.title, priority=it.priority, status=it.status, statement=it.statement) for it in state.items]
        state.baselines = [rc.RequirementBaseline(id=js.new_id("bl"), label=req.label.strip(), notes=req.notes.strip(), created_at=js.utc_now(), snapshot=snap), *state.baselines][:30]
        _save_state(root, area, state)
    return get_overview(root, area)
def delete_baseline(root: Path, area: str, baseline_id: str) -> dict[str, object]:
    path = req_store_path(root, area)
    with js.store_lock(path):
        state = js.load_model_json(path, rc.RequirementsState, rc.RequirementsState)
        if not any(b.id == baseline_id for b in state.baselines):
            raise KeyError(f"Baseline not found: {baseline_id}")
        state.baselines = [b for b in state.baselines if b.id != baseline_id]
        _save_state(root, area, state)
    return get_overview(root, area)


def push_to_work_board(root: Path, area: str, req_id: str) -> dict[str, object]:
    """Create a linked Work Board task from a requirement & store bidirectional task ID."""
    safe_area = area or "knowledge_base"
    state = load_state(root, safe_area)
    item = next((it for it in state.items if it.id == req_id), None)
    if item is None:
        raise KeyError(f"Requirement not found: {req_id}")
    board_path = js.area_store_path(safe_area, "work_board.json", root)
    now, tid = js.utc_now(), js.new_id("tsk")
    desc_lines = [item.statement]
    if item.acceptance:
        desc_lines += ["", "Acceptance Criteria:", *[f"- Given {a.given} | When {a.when} | Then {a.then}" for a in item.acceptance]]
    task = WorkTask(
        id=tid, title=f"[{item.id}] {item.title}"[:200], description="\n".join(desc_lines)[:4000],
        column_id="todo", priority=_MOSCOW_TO_TASK_PRIO.get(item.priority, "medium"),
        tags=[item.id, item.kind, item.priority][:16], created_at=now, updated_at=now,
    )
    with js.store_lock(board_path):
        board = js.load_model_json(board_path, WorkBoardState, WorkBoardState)
        board.tasks = [task, *board.tasks][:2000]
        board_path.parent.mkdir(parents=True, exist_ok=True)
        js.save_model_json(board, board_path, WorkBoardState)
    req_path = req_store_path(root, safe_area)
    with js.store_lock(req_path):
        cur = js.load_model_json(req_path, rc.RequirementsState, rc.RequirementsState)
        cur.items = [it.model_copy(update={"linked_tasks": [*it.linked_tasks, tid][:20], "updated_at": now}) if it.id == req_id else it for it in cur.items]
        _save_state(root, safe_area, cur)
    return {"task_id": tid, "overview": get_overview(root, safe_area)}
