"""Tests for local-only Health & Vitality: daily signals, opt-in cycle, masked calendar sync & exports."""

from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from core.json_store import area_store_path
from features.health import router as health_router


def _client(root: Path, area: str = "knowledge_base") -> TestClient:
    app = FastAPI()
    app.include_router(health_router.build_router(lambda: root, lambda: area))
    return TestClient(app)


def test_daily_hydration_posture_weight_avg_workouts_and_symptoms(tmp_path: Path) -> None:
    client = _client(tmp_path)
    today = date.today().isoformat()
    yest = (date.today() - timedelta(days=1)).isoformat()

    # Fresh workspace creates zero files on read; cycle tracking & calendar sync default OFF
    ov0 = client.get("/api/health").json()
    assert ov0["settings"]["enable_cycle_tracking"] is False
    assert ov0["settings"]["sync_to_work_calendar"] is False
    assert ov0["settings"]["mask_shared_titles"] is True
    assert ov0["analytics"]["cycle_summary"] is None
    assert not (tmp_path / "modules").exists()

    # Log 2 days of weights + 1-tap water & sitting/standing posture deltas
    assert client.put("/api/health/daily", json={"date": yest, "weight": 79.0, "sleep_hours": 7.5, "cycle_flow": "heavy"}).status_code == 200
    # Cycle flow is stripped whenever enable_cycle_tracking is False!
    assert client.get("/api/health").json()["daily_logs"][0]["cycle_flow"] == ""

    assert client.put("/api/health/daily", json={"date": today, "weight": 78.0, "sleep_hours": 8.0, "water_ml": 1500, "sitting_min": 450, "standing_min": 90}).status_code == 200
    r_q = client.post("/api/health/quick", json={"date": today, "water_delta_ml": 500, "standing_delta_min": 30, "sitting_delta_min": 60})
    assert r_q.status_code == 200
    an = r_q.json()["analytics"]
    assert an["water_today_ml"] == 2000 and an["standing_today_min"] == 120 and an["sitting_today_min"] == 510
    assert an["sitting_alert"] is True  # 510 > default 480 min threshold
    assert an["weight_7d_avg"] == 78.5 and an["sleep_7d_avg"] == 7.8

    # Log sport workout & symptom
    w = client.post("/api/health/workouts", json={"date": today, "activity": "Run", "duration_min": 45, "intensity": "high"})
    assert w.status_code == 200 and w.json()["analytics"]["workout_streak_days"] == 1
    wrk_id = w.json()["workouts"][0]["id"]
    s = client.post("/api/health/symptoms", json={"date": today, "time": "14:30", "symptom": "Tension headache", "severity": 3, "body_area": "neck", "triggers": "long sitting", "description": "Started after 4h screen session"})
    assert s.status_code == 200 and s.json()["analytics"]["symptoms_7d_count"] == 1
    sym_id = s.json()["symptoms"][0]["id"]

    # CSV omits cycle columns while opt-in cycle tracking is OFF
    csv_off = client.get("/api/health/export.csv").text
    assert "water_ml,sitting_min,standing_min" in csv_off and "cycle_flow" not in csv_off

    # Delete workout & symptom cleanly
    assert client.delete(f"/api/health/workouts/{wrk_id}").status_code == 200
    assert client.delete(f"/api/health/symptoms/{sym_id}").status_code == 200
    assert client.delete("/api/health/workouts/missing").status_code == 404


def test_opt_in_cycle_tracking_and_privacy_masked_calendar_sync(tmp_path: Path) -> None:
    client = _client(tmp_path)
    today = date.today().isoformat()
    tomorrow = (date.today() + timedelta(days=1)).isoformat()

    # Seed an existing Work OS Calendar event that MUST NEVER be touched by health sync!
    board_path = area_store_path("knowledge_base", "work_board.json", tmp_path)
    board_path.parent.mkdir(parents=True, exist_ok=True)
    board_path.write_text(json.dumps({"events": [{"id": "ev_work", "title": "Sprint Review", "date": tomorrow}]}), encoding="utf-8")

    # Add doctor appointment while sync_to_work_calendar is OFF -> Work OS Calendar stays untouched!
    r_apt = client.post("/api/health/appointments", json={
        "title": "Dermatology Check", "doctor": "Dr. Lindqvist", "specialty": "Dermatology",
        "date": tomorrow, "start_time": "10:00", "end_time": "10:45", "prep_notes": "Ask about vitamin D",
    })
    assert r_apt.status_code == 200
    apt_id = r_apt.json()["appointments"][0]["id"]
    evs0 = json.loads(board_path.read_text(encoding="utf-8"))["events"]
    assert len(evs0) == 1 and evs0[0]["id"] == "ev_work"

    # Turn sync ON with default mask_shared_titles=True -> synced with masked title & ZERO prep notes!
    assert client.patch("/api/health/settings", json={"sync_to_work_calendar": True}).status_code == 200
    evs1 = json.loads(board_path.read_text(encoding="utf-8"))["events"]
    assert len(evs1) == 2
    shared = next(e for e in evs1 if e["id"] != "ev_work")
    assert shared["title"] == "Private Appointment" and shared["notes"] == "" and "vitamin D" not in json.dumps(evs1)

    # Turn mask_shared_titles OFF -> shares real doctor title
    assert client.patch("/api/health/settings", json={"mask_shared_titles": False}).status_code == 200
    evs2 = json.loads(board_path.read_text(encoding="utf-8"))["events"]
    shared2 = next(e for e in evs2 if e["id"] != "ev_work")
    assert "Dermatology Check" in shared2["title"] and "Dr. Lindqvist" in shared2["title"]

    # Turn sync OFF -> removes ONLY health-appt-* events while keeping Sprint Review intact!
    assert client.patch("/api/health/settings", json={"sync_to_work_calendar": False}).status_code == 200
    evs3 = json.loads(board_path.read_text(encoding="utf-8"))["events"]
    assert len(evs3) == 1 and evs3[0]["id"] == "ev_work"

    # Enable opt-in cycle tracking -> logs flow, computes cycle day, appears in CSV & summary
    assert client.patch("/api/health/settings", json={"enable_cycle_tracking": True, "cycle_avg_length": 28}).status_code == 200
    p_start = (date.today() - timedelta(days=3)).isoformat()
    r_c = client.put("/api/health/daily", json={"date": p_start, "cycle_flow": "medium", "cycle_notes": "Mild cramps"})
    assert r_c.status_code == 200
    cyc = r_c.json()["analytics"]["cycle_summary"]
    assert cyc["current_cycle_day"] == 4 and cyc["last_period_start"] == p_start
    assert "cycle_flow" in client.get("/api/health/export.csv").text
    assert "Cycle Tracking" in client.get("/api/health/summary.md").text

    # Local .ics export contains doctor appointment
    ics = client.get("/api/health/calendar.ics").text
    assert "BEGIN:VCALENDAR" in ics and "SUMMARY:Dermatology Check" in ics
    assert client.patch(f"/api/health/appointments/{apt_id}", json={"status": "completed"}).status_code == 200
    assert client.delete(f"/api/health/appointments/{apt_id}").status_code == 200
    assert today in client.get("/api/health/summary.md").text


def test_symlinked_health_store_is_rejected(tmp_path: Path) -> None:
    outside = tmp_path / "secret.json"
    outside.write_text("{}", encoding="utf-8")
    vault = tmp_path / "vault"
    (vault / "modules" / "health_vitality").mkdir(parents=True)
    (vault / "modules" / "health_vitality" / "health.json").symlink_to(outside)
    client = _client(vault)
    assert client.get("/api/health").status_code == 400
