"""Tests for the zero-dependency Calendar Schedule Engine (Daily, Weekdays, Weekly, Monthly, Catch-up)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from core import schedule_engine as se


def test_every_monday_at_0700_live_dedupe_and_catchup() -> None:
    # 2026-11-23 is a Monday!
    sun_late = datetime(2026, 11, 22, 23, 55, tzinfo=UTC)
    mon_0702 = datetime(2026, 11, 23, 7, 2, tzinfo=UTC)
    mon_1530 = datetime(2026, 11, 23, 15, 30, tzinfo=UTC)
    tue_0800 = datetime(2026, 11, 24, 8, 0, tzinfo=UTC)

    # Sunday night -> previous Monday was 6+ days ago -> outside 24h catch-up window
    assert se.latest_due_slot("weekly", schedule_time="07:00", schedule_days=[1], catch_up_missed=True, now=sun_late) is None

    # Monday 07:02 -> due!
    slot = se.latest_due_slot("weekly", schedule_time="07:00", schedule_days=[1], catch_up_missed=False, now=mon_0702)
    assert slot == "2026-11-23T07:00"

    # Already ran for that slot -> NEVER fires twice (DST & restart immune)
    assert se.latest_due_slot("weekly", schedule_time="07:00", schedule_days=[1], catch_up_missed=True, last_slot_key=slot, now=mon_0702) is None

    # Laptop woke up at Monday 15:30 -> polite 24h catch-up fires once when catch_up_missed=True
    assert se.latest_due_slot("weekly", schedule_time="07:00", schedule_days=[1], catch_up_missed=True, now=mon_1530) == "2026-11-23T07:00"
    assert se.latest_due_slot("weekly", schedule_time="07:00", schedule_days=[1], catch_up_missed=False, now=mon_1530) is None

    # Tuesday 08:00 (> 24h past Monday 07:00) -> too stale, politely skipped
    assert se.latest_due_slot("weekly", schedule_time="07:00", schedule_days=[1], catch_up_missed=True, now=tue_0800) is None


def test_weekdays_daily_monthly_and_interval_schedules() -> None:
    # 2026-11-21 is Saturday, 2026-11-20 is Friday
    sat_0805 = datetime(2026, 11, 21, 8, 5, tzinfo=UTC)
    assert se.latest_due_slot("weekdays", schedule_time="08:00", catch_up_missed=False, now=sat_0805) is None
    assert se.latest_due_slot("daily", schedule_time="08:00", catch_up_missed=False, now=sat_0805) == "2026-11-21T08:00"

    first_of_month = datetime(2026, 12, 1, 9, 4, tzinfo=UTC)
    assert se.latest_due_slot("monthly", schedule_time="09:00", schedule_days=[1], catch_up_missed=False, now=first_of_month) == "2026-12-01T09:00"

    # Interval schedule respects schedule_minutes
    now = datetime(2026, 11, 23, 10, 0, tzinfo=UTC)
    assert se.latest_due_slot("interval", schedule_minutes=30, last_run_at=now - timedelta(minutes=10), now=now) is None
    assert se.latest_due_slot("interval", schedule_minutes=30, last_run_at=now - timedelta(minutes=35), now=now) is not None


def test_next_scheduled_run_and_labels() -> None:
    sun_2000 = datetime(2026, 11, 22, 20, 0, tzinfo=UTC)
    nxt = se.next_scheduled_run("weekly", schedule_time="07:00", schedule_days=[1], now=sun_2000)
    assert nxt is not None and nxt.isoweekday() == 1 and nxt.hour == 7 and nxt.minute == 0
    assert se.format_schedule_label("weekly", "07:00", [1]) == "Every Mon at 07:00"
    assert se.format_schedule_label("weekdays", "08:30") == "Weekdays at 08:30"
    assert se.format_schedule_label("daily", "18:00") == "Daily at 18:00"
    assert se.format_schedule_label("monthly", "09:00", [1]) == "Monthly (Day 1) at 09:00"
    assert se.format_schedule_label("interval", schedule_minutes=45) == "Every 45 min"
