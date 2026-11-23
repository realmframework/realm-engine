"""Symlink-safe Health & Vitality persistence and opt-in masked Work Calendar sync."""

from __future__ import annotations

from pathlib import Path

from core import health_contracts as hc
from core.json_store import (
    area_store_path,
    load_model_json,
    save_model_json,
    store_lock,
)
from core.work_contracts import CalendarEvent, WorkBoardState

HEALTH_APPT_UID_PREFIX = "health-appt-"


def health_store_path(root: Path) -> Path:
    mod_dir = root / "modules" / "health_vitality"
    path = mod_dir / "health.json"
    if (root / "modules").is_symlink() or mod_dir.is_symlink() or path.is_symlink():
        raise ValueError("Health storage path cannot be a symbolic link")
    return path


def load_health_state(root: Path) -> hc.HealthState:
    path = health_store_path(root)
    with store_lock(path):
        return load_model_json(path, hc.HealthState, hc.HealthState)


def save_health_state(root: Path, state: hc.HealthState) -> hc.HealthState:
    path = health_store_path(root)
    with store_lock(path):
        path.parent.mkdir(parents=True, exist_ok=True)
        return save_model_json(state, path, hc.HealthState)


def sync_appointments_to_work_calendar(root: Path, area: str, state: hc.HealthState) -> int:
    """Idempotently sync upcoming doctor appointments into Work OS Calendar only when opted in."""
    if not area:
        return 0
    try:
        board_path = area_store_path(area, "work_board.json", root)
    except ValueError:
        return 0
    if not state.settings.sync_to_work_calendar and not board_path.is_file():
        return 0
    with store_lock(board_path):
        board = load_model_json(board_path, WorkBoardState, WorkBoardState)
        kept = [e for e in board.events if not str(e.uid or "").startswith(HEALTH_APPT_UID_PREFIX)]
        added: list[CalendarEvent] = []
        if state.settings.sync_to_work_calendar:
            masked = state.settings.mask_shared_titles
            for a in state.appointments:
                if a.status != "upcoming":
                    continue
                title = "Private Appointment" if masked else (f"{a.title} ({a.doctor})" if a.doctor else a.title)[:200]
                notes = "" if masked else " · ".join(p for p in (a.specialty, a.location, a.prep_notes) if p)[:2000]
                added.append(CalendarEvent(
                    id=f"hl_{a.id}", title=title, notes=notes, kind="event",
                    date=a.date, start_time=a.start_time, end_time=a.end_time,
                    uid=f"{HEALTH_APPT_UID_PREFIX}{a.id}",
                ))
        if len(kept) != len(board.events) or added:
            board.events = [*kept, *added][:2000]
            board_path.parent.mkdir(parents=True, exist_ok=True)
            save_model_json(board, board_path, WorkBoardState)
        return len(added)
