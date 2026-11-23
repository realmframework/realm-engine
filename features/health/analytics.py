"""Deterministic Health & Vitality analytics & monthly calendar markers."""

from __future__ import annotations

from datetime import date, timedelta

from core.health_contracts import HealthState

_FLOW_ACTIVE = frozenset({"spotting", "light", "medium", "heavy"})


def _parse_iso(raw: str) -> date | None:
    try:
        return date.fromisoformat(raw)
    except ValueError:
        return None


def _cycle_summary(state: HealthState, today_d: date) -> dict[str, object] | None:
    if not state.settings.enable_cycle_tracking:
        return None
    flow_dates = sorted(d for lg in state.daily_logs if lg.cycle_flow in _FLOW_ACTIVE and (d := _parse_iso(lg.date)))
    if not flow_dates:
        return {"current_cycle_day": None, "last_period_start": "", "next_estimated_start": "", "avg_length": state.settings.cycle_avg_length}
    starts: list[date] = [flow_dates[0]]
    for d in flow_dates[1:]:
        if (d - starts[-1]).days >= 12:
            starts.append(d)
    last_start, avg_len = starts[-1], state.settings.cycle_avg_length
    if len(starts) >= 2:
        gaps = [(starts[i] - starts[i - 1]).days for i in range(1, len(starts)) if 18 <= (starts[i] - starts[i - 1]).days <= 50]
        if gaps:
            avg_len = round(sum(gaps[-6:]) / len(gaps[-6:]))
    return {
        "current_cycle_day": max(1, (today_d - last_start).days + 1),
        "last_period_start": last_start.isoformat(),
        "next_estimated_start": (last_start + timedelta(days=avg_len)).isoformat(),
        "avg_length": avg_len,
    }


def compute_analytics(state: HealthState, today: str) -> dict[str, object]:
    today_d = _parse_iso(today) or date.today()
    week_ago, prev_week = (today_d - timedelta(days=6)).isoformat(), (today_d - timedelta(days=13)).isoformat()
    t_log = next((lg for lg in state.daily_logs if lg.date == today), None)
    cfg = state.settings

    w_pts = sorted((lg.date, lg.weight) for lg in state.daily_logs if lg.weight is not None)
    w_recent, w_prev = [w for d, w in w_pts if d >= week_ago], [w for d, w in w_pts if prev_week <= d < week_ago]
    w_7d = round(sum(w_recent) / len(w_recent), 2) if w_recent else None
    w_prev_avg = round(sum(w_prev) / len(w_prev), 2) if w_prev else None
    w_delta = round(w_7d - w_prev_avg, 2) if (w_7d is not None and w_prev_avg is not None) else None

    water_today = t_log.water_ml if t_log else 0
    sit_today, stand_today = (t_log.sitting_min if t_log else 0), (t_log.standing_min if t_log else 0)
    posture_tot = sit_today + stand_today
    sleep_7d = [lg.sleep_hours for lg in state.daily_logs if lg.date >= week_ago and lg.sleep_hours is not None]
    w7 = [w for w in state.workouts if w.date >= week_ago]
    w_dates = {w.date for w in state.workouts}
    streak, cur_d = 0, (today_d if today in w_dates else (today_d - timedelta(days=1)))
    while cur_d.isoformat() in w_dates:
        streak += 1
        cur_d -= timedelta(days=1)

    return {
        "weight_latest": w_pts[-1][1] if w_pts else None,
        "weight_7d_avg": w_7d,
        "weight_delta_7d": w_delta,
        "weight_series": [{"date": d, "weight": w} for d, w in w_pts[-14:]],
        "water_today_ml": water_today,
        "water_pct": min(100, round(100 * water_today / max(1, cfg.water_goal_ml))),
        "hydration_hits_7d": sum(1 for lg in state.daily_logs if lg.date >= week_ago and lg.water_ml >= cfg.water_goal_ml),
        "sitting_today_min": sit_today,
        "standing_today_min": stand_today,
        "standing_pct": round(100 * stand_today / posture_tot) if posture_tot else 0,
        "sitting_alert": sit_today > cfg.max_sitting_alert_min,
        "sleep_today_hours": t_log.sleep_hours if t_log else None,
        "sleep_7d_avg": round(sum(sleep_7d) / len(sleep_7d), 1) if sleep_7d else None,
        "workouts_7d_count": len(w7),
        "workouts_7d_min": sum(w.duration_min for w in w7),
        "workout_streak_days": streak,
        "symptoms_7d_count": sum(1 for s in state.symptoms if s.date >= week_ago),
        "upcoming_appointments": sum(1 for a in state.appointments if a.status == "upcoming" and a.date >= today),
        "cycle_summary": _cycle_summary(state, today_d),
    }


def build_calendar_markers(state: HealthState, month_ym: str) -> dict[str, dict[str, object]]:
    prefix = f"{month_ym}-" if len(month_ym) == 7 else ""
    days: dict[str, dict[str, object]] = {}
    def _slot(d: str) -> dict[str, object]:
        return days.setdefault(d, {"appointments": [], "workouts": 0, "symptoms": 0, "cycle_flow": "", "water_ok": False})
    for lg in state.daily_logs:
        if not prefix or lg.date.startswith(prefix):
            s = _slot(lg.date)
            s["water_ok"] = lg.water_ml >= state.settings.water_goal_ml
            if state.settings.enable_cycle_tracking and lg.cycle_flow in _FLOW_ACTIVE:
                s["cycle_flow"] = lg.cycle_flow
    for w in state.workouts:
        if not prefix or w.date.startswith(prefix):
            s = _slot(w.date)
            s["workouts"] = int(str(s["workouts"])) + 1
    for sym in state.symptoms:
        if not prefix or sym.date.startswith(prefix):
            s = _slot(sym.date)
            s["symptoms"] = int(str(s["symptoms"])) + 1
    for ap in state.appointments:
        if ap.status != "cancelled" and (not prefix or ap.date.startswith(prefix)):
            appts = _slot(ap.date)["appointments"]
            if isinstance(appts, list):
                appts.append({"id": ap.id, "title": ap.title, "time": ap.start_time, "doctor": ap.doctor, "status": ap.status})
    return days
