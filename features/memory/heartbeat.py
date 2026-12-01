"""Proactive zero-token local Heartbeat engine & calm Briefing Inbox management."""

from __future__ import annotations

import json
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from core import json_store as js
from core import living_memory as lm
from core.memory_contracts import BriefingItem
from features.memory import service


def _interval_elapsed(last_tick_at: str, interval_minutes: int) -> bool:
    if not last_tick_at:
        return True
    try:
        prev = datetime.fromisoformat(last_tick_at)
        return datetime.now(UTC) - (prev.replace(tzinfo=UTC) if prev.tzinfo is None else prev) >= timedelta(minutes=max(5, interval_minutes))
    except ValueError:
        return True
def _add_briefing_once(briefings: list[BriefingItem], item: BriefingItem) -> bool:
    if item.dedupe_key and any(b.dedupe_key == item.dedupe_key for b in briefings):
        return False
    briefings.insert(0, item)
    return True
def _check_work_deadlines(root: Path, area: str, today: str) -> BriefingItem | None:
    try:
        board_path = js.area_store_path(area, "work_board.json", root)
        raw = json.loads(board_path.read_text(encoding="utf-8")) if board_path.is_file() and not board_path.is_symlink() else None
    except (OSError, ValueError):
        return None
    tasks = raw.get("tasks") if isinstance(raw, dict) else None
    events = raw.get("events") if isinstance(raw, dict) else None
    overdue, due_today = 0, 0
    for tk in (tasks if isinstance(tasks, list) else []):
        if isinstance(tk, dict) and str(tk.get("column_id") or "") != "done" and (due := str(tk.get("due_date") or "").strip()):
            overdue += int(due < today)
            due_today += int(due == today)
    today_evs = [str(e.get("title") or "").strip() for e in (events if isinstance(events, list) else []) if isinstance(e, dict) and str(e.get("date") or "") == today and str(e.get("title") or "").strip()]
    if not overdue and not due_today and not today_evs:
        return None
    parts = [p for p in (f"{overdue} overdue" if overdue else "", f"{due_today} due today" if due_today else "", f"{len(today_evs)} calendar event(s) today ({', '.join(today_evs[:2])})" if today_evs else "") if p]
    return BriefingItem(
        id=js.new_id("brf"), dedupe_key=f"work_deadlines:{area}:{today}:{overdue}:{due_today}:{len(today_evs)}",
        realm_class="mage", severity="urgent" if overdue else "attention", title="Work Board & today's calendar need attention",
        summary=f"Your active workspace has {', '.join(parts)}. Review priorities or prep notes on the Board.",
        action_kind="open_work", action_label="Open Work Board", created_at=js.utc_now(),
    )


def _check_health_appointments(root: Path, today: str) -> BriefingItem | None:
    try:
        hp = js.health_store_path(root)
    except ValueError:
        return None
    if not hp.is_file():
        return None
    try:
        raw = json.loads(hp.read_text(encoding="utf-8"))
        appts = raw.get("appointments") if isinstance(raw, dict) else None
        limit = (date.fromisoformat(today) + timedelta(days=2)).isoformat()
    except (OSError, ValueError):
        return None
    soon = [a for a in (appts if isinstance(appts, list) else []) if isinstance(a, dict) and a.get("status") == "upcoming" and today <= str(a.get("date") or "") <= limit]
    if not soon:
        return None
    first = soon[0]
    return BriefingItem(
        id=js.new_id("brf"), dedupe_key=f"health_appt:{today}:{len(soon)}:{first.get('id', '')}",
        realm_class="cleric", severity="attention", title=f"{len(soon)} upcoming health appointment{'s' if len(soon) != 1 else ''} soon",
        summary=f"Next: {first.get('title', 'Appointment')} on {first.get('date', today)} {first.get('start_time', '')}. Review prep questions in Health & Vitality.",
        action_kind="open_health", action_label="Open Health Hub", created_at=js.utc_now(),
    )


def run_heartbeat(root: Path, area: str = "", *, force: bool = False, work_enabled: bool = False, health_enabled: bool = False) -> dict[str, object]:
    """Run quiet deterministic local Heartbeat checks; stay silent unless something matters."""
    with js.store_lock(lm.state_path(root)):
        state = lm.load_memory_state(root)
        hb = state.heartbeat
        if not force and (not hb.enabled or not _interval_elapsed(hb.last_tick_at, hb.interval_minutes)):
            return {"ran": False, "new_briefings": 0, "new_proposals": 0, "overview": service.get_memory_overview(root, area)}
        today, new_props, added = js.today_iso(), 0, 0

        if hb.check_memory_curation:
            new_props, _ = service.curate_from_daily_logs(root, area)
            state = lm.load_memory_state(root)
            if new_props > 0 and _add_briefing_once(
                state.briefings,
                BriefingItem(
                    id=js.new_id("brf"), dedupe_key=f"curation:{area}:{today}:{new_props}",
                    realm_class="hunter", severity="info",
                    title=f"{new_props} new memory insight{'s' if new_props != 1 else ''} ready for review",
                    summary="Background curation spotted promotable facts or decisions in daily notes. Review them in Curation Queue.",
                    action_kind="open_proposals", action_label="Review Proposals", created_at=js.utc_now(),
                ),
            ):
                added += 1

        if hb.check_work_deadlines and work_enabled and area:
            work_item = _check_work_deadlines(root, area, today)
            if work_item is not None and _add_briefing_once(state.briefings, work_item):
                added += 1

        if health_enabled:
            h_item = _check_health_appointments(root, today)
            if h_item is not None and _add_briefing_once(state.briefings, h_item):
                added += 1

        if hb.check_daily_reflection:
            has_profile = bool(lm.read_md_safe(lm.user_memory_path(root)).strip())
            has_today = bool(lm.read_md_safe(lm.daily_log_path(root, today)).strip())
            if (has_profile or force) and not has_today and _add_briefing_once(
                state.briefings,
                BriefingItem(
                    id=js.new_id("brf"), dedupe_key=f"daily_reflection:{today}",
                    realm_class="cleric", severity="info", title="Quiet daily check-in",
                    summary="No daily note logged yet for today. Prefix notes with Remember: or Decision: to auto-propose long-term memory.",
                    action_kind="open_daily", action_label="Open Daily Log", created_at=js.utc_now(),
                ),
            ):
                added += 1

        state.briefings = state.briefings[:80]
        state.heartbeat = state.heartbeat.model_copy(update={"last_tick_at": js.utc_now()})
        lm.save_memory_state(root, state)
        return {"ran": True, "new_briefings": added, "new_proposals": new_props, "overview": service.get_memory_overview(root, area)}


def mark_all_briefings_read(root: Path, area: str = "") -> dict[str, object]:
    with js.store_lock(lm.state_path(root)):
        state = lm.load_memory_state(root)
        for item in state.briefings:
            item.read = True
        lm.save_memory_state(root, state)
    return service.get_memory_overview(root, area)


def dismiss_briefing(root: Path, briefing_id: str, area: str = "") -> dict[str, object]:
    with js.store_lock(lm.state_path(root)):
        state = lm.load_memory_state(root)
        target = next((b for b in state.briefings if b.id == briefing_id), None)
        if target is None:
            raise KeyError(f"Unknown briefing: {briefing_id}")
        target.dismissed = True
        target.read = True
        lm.save_memory_state(root, state)
    return service.get_memory_overview(root, area)
