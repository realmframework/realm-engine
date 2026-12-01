"""Zero-dependency local calendar schedule engine (Daily / Weekdays / Weekly / Monthly / Interval)."""

from __future__ import annotations

import calendar
from datetime import datetime, timedelta

from core.routine_contracts import ScheduleKind

_LIVE_WINDOW = timedelta(minutes=10)
_CATCHUP_WINDOW = timedelta(hours=24)
_DAY_NAMES = {1: "Mon", 2: "Tue", 3: "Wed", 4: "Thu", 5: "Fri", 6: "Sat", 7: "Sun"}


def parse_hhmm(raw: str) -> tuple[int, int]:
    """Parse ``HH:MM`` into ``(hour, minute)``, falling back cleanly to ``(7, 0)``."""
    parts = str(raw or "07:00").strip().split(":")
    if len(parts) != 2:
        return 7, 0
    try:
        hh, mm = int(parts[0]), int(parts[1])
    except ValueError:
        return 7, 0
    return (hh, mm) if 0 <= hh <= 23 and 0 <= mm <= 59 else (7, 0)


def normalize_days(kind: ScheduleKind, days: list[int] | None) -> list[int]:
    if kind == "weekdays":
        return [1, 2, 3, 4, 5]
    if kind == "daily":
        return [1, 2, 3, 4, 5, 6, 7]
    if kind == "weekly":
        clean = sorted({int(d) for d in (days or []) if 1 <= int(d) <= 7})
        return clean or [1]
    if kind == "monthly":
        clean = sorted({int(d) for d in (days or []) if 1 <= int(d) <= 28})
        return clean or [1]
    return []


def slot_key_for(dt_local: datetime) -> str:
    """Canonical wall-clock slot key (immune to DST fall-back double triggers)."""
    return dt_local.strftime("%Y-%m-%dT%H:%M")


def _local_now(now: datetime | None = None) -> datetime:
    if now is None:
        return datetime.now().astimezone()
    return now if now.tzinfo is not None else now.replace(tzinfo=datetime.now().astimezone().tzinfo)


def _matches_day(kind: ScheduleKind, day_dt: datetime, days: list[int]) -> bool:
    if kind == "daily":
        return True
    if kind == "weekdays":
        return day_dt.isoweekday() <= 5
    if kind == "weekly":
        return day_dt.isoweekday() in days
    if kind == "monthly":
        return day_dt.day in days
    return False


def latest_scheduled_slot(kind: ScheduleKind, schedule_time: str, schedule_days: list[int] | None, now: datetime | None = None) -> datetime | None:
    """Return the most recent local calendar slot ``<= now`` (searches up to 35 days back)."""
    if kind == "interval":
        return None
    ref, (hh, mm), days = _local_now(now), parse_hhmm(schedule_time), normalize_days(kind, schedule_days)
    for delta in range(0, 36):
        cand_date = (ref - timedelta(days=delta)).date()
        cand = datetime(cand_date.year, cand_date.month, cand_date.day, hh, mm, tzinfo=ref.tzinfo)
        if cand <= ref and _matches_day(kind, cand, days):
            return cand
    return None

def latest_due_slot(kind: ScheduleKind, *, schedule_time: str = "07:00", schedule_days: list[int] | None = None, schedule_minutes: int = 60, catch_up_missed: bool = True, last_slot_key: str = "", last_run_at: datetime | None = None, now: datetime | None = None) -> str | None:
    """Return a due slot key if a schedule should fire now, else ``None``."""
    ref = _local_now(now)
    if kind == "interval":
        mins = max(5, int(schedule_minutes or 0))
        if last_run_at is None or (ref - _local_now(last_run_at)) >= timedelta(minutes=mins):
            return slot_key_for(ref)
        return None
    latest = latest_scheduled_slot(kind, schedule_time, schedule_days, now=ref)
    if latest is None or (key := slot_key_for(latest)) == last_slot_key:
        return None
    age = ref - latest
    return key if timedelta(0) <= age <= (_CATCHUP_WINDOW if catch_up_missed else _LIVE_WINDOW) else None

def next_scheduled_run(kind: ScheduleKind, *, schedule_time: str = "07:00", schedule_days: list[int] | None = None, schedule_minutes: int = 60, last_run_at: datetime | None = None, now: datetime | None = None) -> datetime | None:
    """Return the next upcoming local run timestamp."""
    ref = _local_now(now)
    if kind == "interval":
        mins = max(5, int(schedule_minutes or 60))
        nxt = (_local_now(last_run_at) if last_run_at is not None else ref) + timedelta(minutes=mins)
        return nxt if nxt > ref else ref + timedelta(minutes=mins)
    (hh, mm), days = parse_hhmm(schedule_time), normalize_days(kind, schedule_days)
    for delta in range(0, 62):
        cand_date = (ref + timedelta(days=delta)).date()
        if cand_date.day > calendar.monthrange(cand_date.year, cand_date.month)[1]:
            continue
        cand = datetime(cand_date.year, cand_date.month, cand_date.day, hh, mm, tzinfo=ref.tzinfo)
        if cand > ref and _matches_day(kind, cand, days):
            return cand
    return None

def format_schedule_label(kind: ScheduleKind, schedule_time: str = "07:00", schedule_days: list[int] | None = None, schedule_minutes: int = 60) -> str:
    """Return a concise English fallback label (UI localizes cleanly via i18n keys)."""
    hh, mm = parse_hhmm(schedule_time)
    t_str, days = f"{hh:02d}:{mm:02d}", normalize_days(kind, schedule_days)
    if kind == "daily":
        return f"Daily at {t_str}"
    if kind == "weekdays":
        return f"Weekdays at {t_str}"
    if kind == "weekly":
        return f"Every {', '.join(_DAY_NAMES.get(d, str(d)) for d in days)} at {t_str}"
    if kind == "monthly":
        return f"Monthly ({', '.join(f'Day {d}' for d in days)}) at {t_str}"
    return f"Every {max(5, int(schedule_minutes or 60))} min"
