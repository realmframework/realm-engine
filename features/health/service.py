"""Health & Vitality CRUD operations for daily logs, 1-tap deltas, workouts, symptoms & appointments."""

from __future__ import annotations

from pathlib import Path

from core import health_contracts as hc
from core import json_store as js
from features.health import analytics, exporters, store


def get_health_overview(root: Path, *, month: str = "") -> dict[str, object]:
    state, today = store.load_health_state(root), js.today_iso()
    ym = month if (len(month) == 7 and month[4] == "-") else today[:7]
    today_entry = next((lg for lg in state.daily_logs if lg.date == today), hc.DailyHealthEntry(date=today))
    return {
        "today": today,
        "month": ym,
        "settings": state.settings.model_dump(),
        "today_entry": today_entry.model_dump(),
        "daily_logs": [lg.model_dump() for lg in sorted(state.daily_logs, key=lambda x: x.date, reverse=True)[:90]],
        "workouts": [w.model_dump() for w in sorted(state.workouts, key=lambda x: (x.date, x.created_at), reverse=True)[:120]],
        "symptoms": [s.model_dump() for s in sorted(state.symptoms, key=lambda x: (x.date, x.created_at), reverse=True)[:120]],
        "appointments": [a.model_dump() for a in sorted(state.appointments, key=lambda x: (x.date, x.start_time))[:120]],
        "analytics": analytics.compute_analytics(state, today),
        "calendar_markers": analytics.build_calendar_markers(state, ym),
        "weekly_summary_md": exporters.build_weekly_summary_md(state, today),
    }


def upsert_daily_entry(root: Path, entry: hc.DailyHealthEntry) -> dict[str, object]:
    js.validate_iso_date(entry.date, allow_empty=False, field_name="date")
    path = store.health_store_path(root)
    with js.store_lock(path):
        state = js.load_model_json(path, hc.HealthState, hc.HealthState)
        clean = entry if state.settings.enable_cycle_tracking else entry.model_copy(update={"cycle_flow": "", "cycle_notes": ""})
        state.daily_logs = sorted([clean, *[lg for lg in state.daily_logs if lg.date != clean.date]], key=lambda x: x.date, reverse=True)[:1500]
        store.save_health_state(root, state)
    return get_health_overview(root, month=clean.date[:7])


def apply_quick_delta(root: Path, req: hc.QuickDeltaRequest) -> dict[str, object]:
    day = js.validate_iso_date(req.date, allow_empty=True, field_name="date") or js.today_iso()
    path = store.health_store_path(root)
    with js.store_lock(path):
        state = js.load_model_json(path, hc.HealthState, hc.HealthState)
        cur = next((lg for lg in state.daily_logs if lg.date == day), hc.DailyHealthEntry(date=day))
        updated = cur.model_copy(update={
            "water_ml": max(0, min(15000, cur.water_ml + req.water_delta_ml)),
            "standing_min": max(0, min(1440, cur.standing_min + req.standing_delta_min)),
            "sitting_min": max(0, min(1440, cur.sitting_min + req.sitting_delta_min)),
        })
        state.daily_logs = sorted([updated, *[lg for lg in state.daily_logs if lg.date != day]], key=lambda x: x.date, reverse=True)[:1500]
        store.save_health_state(root, state)
    return get_health_overview(root, month=day[:7])


def add_workout(root: Path, req: hc.WorkoutCreateRequest) -> dict[str, object]:
    js.validate_iso_date(req.date, allow_empty=False, field_name="date")
    item = hc.WorkoutEntry(id=js.new_id("wrk"), date=req.date, activity=req.activity.strip(), duration_min=req.duration_min, intensity=req.intensity, notes=req.notes.strip(), created_at=js.utc_now())
    path = store.health_store_path(root)
    with js.store_lock(path):
        state = js.load_model_json(path, hc.HealthState, hc.HealthState)
        state.workouts = [item, *state.workouts][:1500]
        store.save_health_state(root, state)
    return get_health_overview(root, month=req.date[:7])


def delete_workout(root: Path, workout_id: str) -> dict[str, object]:
    path = store.health_store_path(root)
    with js.store_lock(path):
        state = js.load_model_json(path, hc.HealthState, hc.HealthState)
        if not any(w.id == workout_id for w in state.workouts):
            raise KeyError(f"Workout not found: {workout_id}")
        state.workouts = [w for w in state.workouts if w.id != workout_id]
        store.save_health_state(root, state)
    return get_health_overview(root)


def add_symptom(root: Path, req: hc.SymptomCreateRequest) -> dict[str, object]:
    js.validate_iso_date(req.date, allow_empty=False, field_name="date")
    item = hc.SymptomEntry(id=js.new_id("sym"), date=req.date, time=req.time, symptom=req.symptom.strip(), severity=req.severity, body_area=req.body_area.strip(), triggers=req.triggers.strip(), description=req.description.strip(), created_at=js.utc_now())
    path = store.health_store_path(root)
    with js.store_lock(path):
        state = js.load_model_json(path, hc.HealthState, hc.HealthState)
        state.symptoms = [item, *state.symptoms][:1500]
        store.save_health_state(root, state)
    return get_health_overview(root, month=req.date[:7])


def delete_symptom(root: Path, symptom_id: str) -> dict[str, object]:
    path = store.health_store_path(root)
    with js.store_lock(path):
        state = js.load_model_json(path, hc.HealthState, hc.HealthState)
        if not any(s.id == symptom_id for s in state.symptoms):
            raise KeyError(f"Symptom not found: {symptom_id}")
        state.symptoms = [s for s in state.symptoms if s.id != symptom_id]
        store.save_health_state(root, state)
    return get_health_overview(root)


def add_appointment(root: Path, area: str, req: hc.AppointmentCreateRequest) -> dict[str, object]:
    js.validate_iso_date(req.date, allow_empty=False, field_name="date")
    item = hc.DoctorAppointment(id=js.new_id("apt"), title=req.title.strip(), doctor=req.doctor.strip(), specialty=req.specialty.strip(), location=req.location.strip(), date=req.date, start_time=req.start_time, end_time=req.end_time, prep_notes=req.prep_notes.strip(), status="upcoming", created_at=js.utc_now())
    path = store.health_store_path(root)
    with js.store_lock(path):
        state = js.load_model_json(path, hc.HealthState, hc.HealthState)
        state.appointments = [item, *state.appointments][:500]
        store.save_health_state(root, state)
    store.sync_appointments_to_work_calendar(root, area, state)
    return get_health_overview(root, month=req.date[:7])


def update_appointment_status(root: Path, area: str, appt_id: str, status: hc.AppointmentStatus) -> dict[str, object]:
    path = store.health_store_path(root)
    with js.store_lock(path):
        state = js.load_model_json(path, hc.HealthState, hc.HealthState)
        if not any(a.id == appt_id for a in state.appointments):
            raise KeyError(f"Appointment not found: {appt_id}")
        state.appointments = [a.model_copy(update={"status": status}) if a.id == appt_id else a for a in state.appointments]
        store.save_health_state(root, state)
    store.sync_appointments_to_work_calendar(root, area, state)
    return get_health_overview(root)


def delete_appointment(root: Path, area: str, appt_id: str) -> dict[str, object]:
    path = store.health_store_path(root)
    with js.store_lock(path):
        state = js.load_model_json(path, hc.HealthState, hc.HealthState)
        if not any(a.id == appt_id for a in state.appointments):
            raise KeyError(f"Appointment not found: {appt_id}")
        state.appointments = [a for a in state.appointments if a.id != appt_id]
        store.save_health_state(root, state)
    store.sync_appointments_to_work_calendar(root, area, state)
    return get_health_overview(root)


def update_settings(root: Path, area: str, patch: hc.HealthSettingsPatch) -> dict[str, object]:
    path = store.health_store_path(root)
    with js.store_lock(path):
        state = js.load_model_json(path, hc.HealthState, hc.HealthState)
        updates = patch.model_dump(exclude_none=True, exclude={"clear_target_weight"})
        if patch.clear_target_weight:
            updates["target_weight"] = None
        state.settings = state.settings.model_copy(update=updates)
        store.save_health_state(root, state)
    store.sync_appointments_to_work_calendar(root, area, state)
    return get_health_overview(root)
