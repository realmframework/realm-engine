"""Cleric weekly Markdown summary, RFC 5545 .ics calendar & privacy-respecting CSV exporters."""

from __future__ import annotations

import csv
import io
from datetime import date, timedelta

from core.health_contracts import HealthState
from core.spreadsheet import safe_cell
from features.health import analytics


def build_weekly_summary_md(state: HealthState, today: str) -> str:
    stats = analytics.compute_analytics(state, today)
    unit = state.settings.weight_unit
    lines = [
        f"# Cleric Weekly Health & Vitality Summary ({today})",
        "",
        f"- **Weight (7d avg):** {stats['weight_7d_avg'] or '—'} {unit} (latest: {stats['weight_latest'] or '—'} {unit})",
        f"- **Hydration:** {stats['water_today_ml']} / {state.settings.water_goal_ml} ml today ({stats['hydration_hits_7d']}/7 days at goal)",
        f"- **Posture Balance Today:** {stats['standing_today_min']} min standing · {stats['sitting_today_min']} min sitting",
        f"- **Sleep (7d avg):** {stats['sleep_7d_avg'] or '—'} h (goal: {state.settings.sleep_goal_hours} h)",
        f"- **Sport & Movement (7d):** {stats['workouts_7d_count']} sessions · {stats['workouts_7d_min']} min (streak: {stats['workout_streak_days']}d)",
    ]
    if isinstance(cyc := stats.get("cycle_summary"), dict) and cyc.get("current_cycle_day"):
        lines.append(f"- **Cycle Tracking (Opt-In):** Day {cyc['current_cycle_day']} (est. next start: {cyc['next_estimated_start']})")
    cutoff = (date.fromisoformat(today) - timedelta(days=14)).isoformat()
    recent_syms = sorted((s for s in state.symptoms if s.date >= cutoff), key=lambda x: x.date, reverse=True)[:10]
    if recent_syms:
        lines += ["", "## Recent Symptoms Log", *[f"- **{s.date}** {s.symptom} (severity {s.severity}/5{', ' + s.body_area if s.body_area else ''}): {s.description or s.triggers or 'Logged'}" for s in recent_syms]]
    upcoming = sorted((a for a in state.appointments if a.status == "upcoming" and a.date >= today), key=lambda x: (x.date, x.start_time))[:8]
    if upcoming:
        lines += ["", "## Upcoming Doctor Appointments", *[f"- **{a.date} {a.start_time}** {a.title}{(' · ' + a.doctor) if a.doctor else ''}{(' — Prep: ' + a.prep_notes) if a.prep_notes else ''}" for a in upcoming]]
    return "\n".join(lines) + "\n"


def _esc_ics(raw: str) -> str:
    return str(raw or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def build_appointments_ics(state: HealthState) -> str:
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//REALM Engine//Health Vitality//EN", "X-WR-CALNAME:REALM Health Appointments"]
    for a in state.appointments:
        if a.status == "cancelled":
            continue
        ymd = a.date.replace("-", "")
        lines += ["BEGIN:VEVENT", f"UID:health-appt-{a.id}@realm.local"]
        if a.start_time:
            st = a.start_time.replace(":", "") + "00"
            et = (a.end_time.replace(":", "") + "00") if a.end_time else st
            lines += [f"DTSTART:{ymd}T{st}", f"DTEND:{ymd}T{et}"]
        else:
            lines.append(f"DTSTART;VALUE=DATE:{ymd}")
        lines.append(f"SUMMARY:{_esc_ics(a.title)}")
        if a.location:
            lines.append(f"LOCATION:{_esc_ics(a.location)}")
        if desc := " | ".join(p for p in (a.doctor, a.specialty, a.prep_notes) if p):
            lines.append(f"DESCRIPTION:{_esc_ics(desc)}")
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


def build_daily_csv(state: HealthState) -> str:
    buf = io.StringIO()
    cols = ["date", "weight", "water_ml", "sitting_min", "standing_min", "sleep_hours", "sleep_quality", "energy", "steps", "notes"]
    if state.settings.enable_cycle_tracking:
        cols += ["cycle_flow", "cycle_notes"]
    writer = csv.DictWriter(buf, fieldnames=cols)
    writer.writeheader()
    for lg in sorted(state.daily_logs, key=lambda x: x.date):
        writer.writerow({k: safe_cell(getattr(lg, k)) for k in cols})
    return buf.getvalue()
