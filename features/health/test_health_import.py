"""Tests for local-only Apple Health XML/ZIP & CSV importer (zero cloud, XXE-safe, non-destructive)."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from features.health import router as health_router

_SAMPLE_APPLE_XML = """<?xml version="1.0" encoding="UTF-8"?>
<HealthData locale="en_US">
  <Record type="HKQuantityTypeIdentifierBodyMass" unit="lb" value="170.0" startDate="2026-11-20 07:30:00 +0100" endDate="2026-11-20 07:30:00 +0100"/>
  <Record type="HKQuantityTypeIdentifierDietaryWater" unit="L" value="1.5" startDate="2026-11-20 12:00:00 +0100" endDate="2026-11-20 12:00:00 +0100"/>
  <Record type="HKQuantityTypeIdentifierAppleStandTime" unit="min" value="95" startDate="2026-11-20 18:00:00 +0100" endDate="2026-11-20 18:00:00 +0100"/>
  <Record type="HKQuantityTypeIdentifierStepCount" unit="count" value="8420" startDate="2026-11-20 19:00:00 +0100" endDate="2026-11-20 19:00:00 +0100"/>
  <Record type="HKCategoryTypeIdentifierSleepAnalysis" value="HKCategoryValueSleepAnalysisAsleepCore" startDate="2026-11-20 23:00:00 +0100" endDate="2026-11-21 06:30:00 +0100"/>
  <Workout workoutActivityType="HKWorkoutActivityTypeRunning" duration="35.0" startDate="2026-11-20 08:00:00 +0100" endDate="2026-11-20 08:35:00 +0100"/>
</HealthData>
"""


def _client(root: Path) -> TestClient:
    app = FastAPI()
    app.include_router(health_router.build_router(lambda: root, lambda: "kb"))
    return TestClient(app)


def test_apple_health_xml_and_zip_import_with_workout_dedup(tmp_path: Path) -> None:
    client = _client(tmp_path)
    # Seed an existing note so we prove non-destructive merge preserves user notes
    assert client.put("/api/health/daily", json={"date": "2026-11-20", "notes": "Felt energized"}).status_code == 200

    # Import raw Apple Health XML
    r1 = client.post("/api/health/import", files={"file": ("export.xml", _SAMPLE_APPLE_XML.encode("utf-8"), "application/xml")})
    assert r1.status_code == 200
    body = r1.json()
    assert body["source_format"] == "apple_health_xml" and body["imported_days"] == 1 and body["imported_workouts"] == 1
    day = next(d for d in body["overview"]["daily_logs"] if d["date"] == "2026-11-20")
    assert round(day["weight"], 1) == 77.1 and day["water_ml"] == 1500 and day["standing_min"] == 95 and day["steps"] == 8420 and day["sleep_hours"] == 7.5
    assert day["notes"] == "Felt energized"
    assert body["overview"]["workouts"][0]["activity"] == "Running"

    # Re-importing inside an Apple Health export.zip deduplicates the existing workout cleanly
    zbuf = io.BytesIO()
    with zipfile.ZipFile(zbuf, "w") as zf:
        zf.writestr("apple_health_export/export.xml", _SAMPLE_APPLE_XML)
    r2 = client.post("/api/health/import", files={"file": ("export.zip", zbuf.getvalue(), "application/zip")})
    assert r2.status_code == 200 and r2.json()["imported_workouts"] == 0 and len(r2.json()["overview"]["workouts"]) == 1


def test_health_csv_import_and_xxe_rejection(tmp_path: Path) -> None:
    client = _client(tmp_path)
    csv_text = "date,weight_kg,water_ml,sitting_min,standing_min,sleep_hours,energy,steps,notes\n2026-11-21,76.4,2400,320,160,8.0,4,9100,Good walk\n"
    r_csv = client.post("/api/health/import", files={"file": ("daily.csv", csv_text.encode("utf-8"), "text/csv")})
    assert r_csv.status_code == 200 and r_csv.json()["source_format"] == "csv" and r_csv.json()["imported_days"] == 1
    day = next(d for d in r_csv.json()["overview"]["daily_logs"] if d["date"] == "2026-11-21")
    assert day["weight"] == 76.4 and day["water_ml"] == 2400 and day["standing_min"] == 160 and day["notes"] == "Good walk"

    # XML DTD / XXE bomb is strictly blocked with 400
    xxe = b'<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY xxe SYSTEM "file:///etc/passwd">]><HealthData/>'
    r_xxe = client.post("/api/health/import", files={"file": ("evil.xml", xxe, "application/xml")})
    assert r_xxe.status_code == 400 and "blocked" in r_xxe.json()["detail"].lower()
