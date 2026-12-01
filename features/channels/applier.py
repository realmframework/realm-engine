"""Atomic local applier routing parsed mobile captures into Health, Work OS, or Codex Inbox."""

from __future__ import annotations

import re
from pathlib import Path

from core import channel_contracts as cc
from core import health_contracts as hc
from core import json_store as js
from core import policy
from core import work_contracts as wc
from core.db import atomic_write_text

_SUB_RE = re.compile(r"[^a-zA-Z0-9_-]+")


def _int_val(raw: object) -> int:
    try:
        return int(float(str(raw or 0)))
    except ValueError:
        return 0


def _float_val(raw: object) -> float | None:
    try:
        return float(str(raw)) if raw is not None else None
    except ValueError:
        return None


def _apply_health(root: Path, data: dict[str, object]) -> str:
    path = js.health_store_path(root)
    day = str(data.get("date") or js.today_iso())
    with js.store_lock(path):
        st = js.load_model_json(path, hc.HealthState, hc.HealthState)
        if sym := str(data.get("symptom") or "").strip():
            st.symptoms.insert(0, hc.SymptomEntry(id=js.new_id("sym"), date=day, symptom=sym[:100], severity=2, description="Captured via Mobile Channels", created_at=js.utc_now()))
            st.symptoms = st.symptoms[:1500]
        else:
            cur = next((e for e in st.daily_logs if e.date == day), None) or hc.DailyHealthEntry(date=day)
            upd: dict[str, object] = {}
            if (w := _float_val(data.get("weight"))) is not None and 20.0 <= w <= 500.0:
                upd["weight"] = round(w, 2)
            if (wd := _int_val(data.get("water_delta_ml"))) > 0:
                upd["water_ml"] = min(15000, cur.water_ml + wd)
            if (sd := _int_val(data.get("standing_delta_min"))) > 0:
                upd["standing_min"] = min(1440, cur.standing_min + sd)
            if (sitd := _int_val(data.get("sitting_delta_min"))) > 0:
                upd["sitting_min"] = min(1440, cur.sitting_min + sitd)
            if (sl := _float_val(data.get("sleep_hours"))) is not None and 0.0 <= sl <= 24.0:
                upd["sleep_hours"] = round(sl, 2)
            if (stp := _int_val(data.get("steps"))) > 0:
                upd["steps"] = min(150000, max(cur.steps, stp))
            if upd:
                nxt = cur.model_copy(update=upd)
                st.daily_logs = sorted([nxt, *[e for e in st.daily_logs if e.date != day]], key=lambda e: e.date, reverse=True)[:1500]
            wk = data.get("workout")
            if isinstance(wk, dict):
                act = str(wk.get("activity") or "Workout")[:60]
                dur = max(1, min(720, _int_val(wk.get("duration_min")) or 30))
                st.workouts.insert(0, hc.WorkoutEntry(id=js.new_id("wrk"), date=day, activity=act, duration_min=dur, intensity="moderate", notes=str(wk.get("notes") or "")[:400], created_at=js.utc_now()))
                st.workouts = st.workouts[:1500]
        path.parent.mkdir(parents=True, exist_ok=True)
        js.save_model_json(st, path, hc.HealthState)
    return f"Updated Health & Vitality ({day})"


def _default_board() -> wc.WorkBoardState:
    return wc.WorkBoardState(columns=[
        wc.BoardColumn(id="todo", title="To Do"),
        wc.BoardColumn(id="doing", title="In Progress", color="#F59E0B"),
        wc.BoardColumn(id="done", title="Done", color="#38D399", is_done=True),
    ])


def _apply_work_task(root: Path, area: str, data: dict[str, object]) -> str:
    path = js.area_store_path(area, "work_board.json", root)
    title = str(data.get("title") or "").strip()[:180]
    if not title:
        raise ValueError("Task title is empty.")
    prio_raw = str(data.get("priority") or "medium").lower()
    prio: wc.PriorityLevel = prio_raw if prio_raw in ("low", "medium", "high", "urgent") else "medium"  # type: ignore[assignment]
    due = str(data.get("due_date") or "")
    now = js.utc_now()
    with js.store_lock(path):
        st = js.load_model_json(path, wc.WorkBoardState, _default_board)
        col_id = st.columns[0].id if st.columns else "todo"
        task = wc.WorkTask(id=js.new_id("tsk"), title=title, description="Captured via Mobile Channels", column_id=col_id, priority=prio, due_date=due, tags=["mobile"], created_at=now, updated_at=now)
        st.tasks.insert(0, task)
        path.parent.mkdir(parents=True, exist_ok=True)
        js.save_model_json(st, path, wc.WorkBoardState)
    return f"Added Work OS task: {title}"


def _apply_codex_note(root: Path, area: str, subfolder: str, item: cc.ChannelCaptureItem, data: dict[str, object]) -> str:
    area_dir = (root / (area.strip() or "knowledge_base")).resolve()
    if not area_dir.is_relative_to(root.resolve()) or area_dir.is_symlink():
        raise ValueError("Invalid workspace area path.")
    sub = _SUB_RE.sub("-", subfolder.strip().lower()).strip("-")[:48] or "inbox"
    inbox_dir = area_dir / sub
    if inbox_dir.is_symlink():
        raise ValueError("Inbox folder cannot be a symbolic link.")
    inbox_dir.mkdir(parents=True, exist_ok=True)
    target = inbox_dir / "mobile-inbox.md"
    if target.is_symlink():
        raise ValueError("Mobile inbox file cannot be a symbolic link.")
    day = str(data.get("date") or js.today_iso())
    body = str(data.get("text") or item.raw_text).strip()
    header = "---\ntitle: Mobile Channels Inbox\ntags: [inbox, mobile]\n---\n\n# Mobile Channels Inbox\n\n> External Reach captures — review as untrusted input material.\n\n"
    existing = target.read_text(encoding="utf-8") if target.is_file() else header
    entry = f"- **{day}** *({item.channel} · {item.sender})*: {body}\n"
    atomic_write_text(target, existing.rstrip() + "\n" + entry)
    return f"Appended to {sub}/mobile-inbox.md"


def apply_capture_item(root: Path, area: str, item: cc.ChannelCaptureItem, *, subfolder: str = "inbox") -> str:
    """Apply all parsed actions in a capture item atomically and return a concise receipt."""
    receipts: list[str] = []
    for act in item.parsed_actions:
        if act.target == "health":
            if policy.is_module_policy_disabled("health_vitality", root):
                continue
            receipts.append(_apply_health(root, act.data))
        elif act.target == "work_task":
            if policy.is_module_policy_disabled("work_os", root):
                continue
            receipts.append(_apply_work_task(root, area, act.data))
        else:
            receipts.append(_apply_codex_note(root, area, subfolder, item, act.data))
    return " · ".join(receipts) or "Captured"
