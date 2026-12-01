"""Strict Pydantic v2 contracts for the local-only Health & Vitality module (Cleric)."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from core.contracts import StrictModel

WeightUnit = Literal["kg", "lb"]
WorkoutIntensity = Literal["low", "moderate", "high"]
CycleFlow = Literal["", "none", "spotting", "light", "medium", "heavy"]
AppointmentStatus = Literal["upcoming", "completed", "cancelled"]
_DATE_RE = r"^\d{4}-\d{2}-\d{2}$"
_TIME_RE = r"^$|^([01]\d|2[0-3]):[0-5]\d$"


class HealthSettings(StrictModel):
    weight_unit: WeightUnit = "kg"
    target_weight: float | None = Field(default=None, ge=20.0, le=500.0)
    water_goal_ml: int = Field(default=2500, ge=500, le=8000)
    sleep_goal_hours: float = Field(default=8.0, ge=4.0, le=12.0)
    standing_goal_min: int = Field(default=120, ge=0, le=720)
    max_sitting_alert_min: int = Field(default=480, ge=60, le=960)
    enable_cycle_tracking: bool = False
    cycle_avg_length: int = Field(default=28, ge=20, le=45)
    sync_to_work_calendar: bool = False
    mask_shared_titles: bool = True


class DailyHealthEntry(StrictModel):
    date: str = Field(..., pattern=_DATE_RE)
    weight: float | None = Field(default=None, ge=20.0, le=500.0)
    water_ml: int = Field(default=0, ge=0, le=15000)
    sitting_min: int = Field(default=0, ge=0, le=1440)
    standing_min: int = Field(default=0, ge=0, le=1440)
    sleep_hours: float | None = Field(default=None, ge=0.0, le=24.0)
    sleep_quality: int = Field(default=0, ge=0, le=5)
    energy: int = Field(default=0, ge=0, le=5)
    steps: int = Field(default=0, ge=0, le=150000)
    cycle_flow: CycleFlow = ""
    cycle_notes: str = Field(default="", max_length=300)
    notes: str = Field(default="", max_length=1000)


class WorkoutEntry(StrictModel):
    id: str = Field(..., min_length=1, max_length=40)
    date: str = Field(..., pattern=_DATE_RE)
    activity: str = Field(..., min_length=1, max_length=60)
    duration_min: int = Field(..., ge=1, le=720)
    intensity: WorkoutIntensity = "moderate"
    notes: str = Field(default="", max_length=400)
    created_at: str = Field(default="", max_length=64)


class SymptomEntry(StrictModel):
    id: str = Field(..., min_length=1, max_length=40)
    date: str = Field(..., pattern=_DATE_RE)
    time: str = Field(default="", pattern=_TIME_RE)
    symptom: str = Field(..., min_length=1, max_length=100)
    severity: int = Field(default=2, ge=1, le=5)
    body_area: str = Field(default="", max_length=60)
    triggers: str = Field(default="", max_length=200)
    description: str = Field(default="", max_length=800)
    created_at: str = Field(default="", max_length=64)


class DoctorAppointment(StrictModel):
    id: str = Field(..., min_length=1, max_length=40)
    title: str = Field(..., min_length=1, max_length=120)
    doctor: str = Field(default="", max_length=100)
    specialty: str = Field(default="", max_length=80)
    location: str = Field(default="", max_length=160)
    date: str = Field(..., pattern=_DATE_RE)
    start_time: str = Field(default="", pattern=_TIME_RE)
    end_time: str = Field(default="", pattern=_TIME_RE)
    prep_notes: str = Field(default="", max_length=1000)
    status: AppointmentStatus = "upcoming"
    created_at: str = Field(default="", max_length=64)


class HealthState(StrictModel):
    schema_version: int = 1
    settings: HealthSettings = Field(default_factory=HealthSettings)
    daily_logs: list[DailyHealthEntry] = Field(default_factory=list, max_length=1500)
    workouts: list[WorkoutEntry] = Field(default_factory=list, max_length=1500)
    symptoms: list[SymptomEntry] = Field(default_factory=list, max_length=1500)
    appointments: list[DoctorAppointment] = Field(default_factory=list, max_length=500)


class QuickDeltaRequest(StrictModel):
    date: str = Field(default="", max_length=10)
    water_delta_ml: int = Field(default=0, ge=-4000, le=4000)
    standing_delta_min: int = Field(default=0, ge=-360, le=360)
    sitting_delta_min: int = Field(default=0, ge=-360, le=360)


class WorkoutCreateRequest(StrictModel):
    date: str = Field(..., pattern=_DATE_RE)
    activity: str = Field(..., min_length=1, max_length=60)
    duration_min: int = Field(..., ge=1, le=720)
    intensity: WorkoutIntensity = "moderate"
    notes: str = Field(default="", max_length=400)


class SymptomCreateRequest(StrictModel):
    date: str = Field(..., pattern=_DATE_RE)
    time: str = Field(default="", pattern=_TIME_RE)
    symptom: str = Field(..., min_length=1, max_length=100)
    severity: int = Field(default=2, ge=1, le=5)
    body_area: str = Field(default="", max_length=60)
    triggers: str = Field(default="", max_length=200)
    description: str = Field(default="", max_length=800)


class AppointmentCreateRequest(StrictModel):
    title: str = Field(..., min_length=1, max_length=120)
    doctor: str = Field(default="", max_length=100)
    specialty: str = Field(default="", max_length=80)
    location: str = Field(default="", max_length=160)
    date: str = Field(..., pattern=_DATE_RE)
    start_time: str = Field(default="", pattern=_TIME_RE)
    end_time: str = Field(default="", pattern=_TIME_RE)
    prep_notes: str = Field(default="", max_length=1000)


class AppointmentStatusPatch(StrictModel):
    status: AppointmentStatus


class HealthSettingsPatch(StrictModel):
    weight_unit: WeightUnit | None = None
    target_weight: float | None = Field(default=None, ge=20.0, le=500.0)
    clear_target_weight: bool = False
    water_goal_ml: int | None = Field(default=None, ge=500, le=8000)
    sleep_goal_hours: float | None = Field(default=None, ge=4.0, le=12.0)
    standing_goal_min: int | None = Field(default=None, ge=0, le=720)
    max_sitting_alert_min: int | None = Field(default=None, ge=60, le=960)
    enable_cycle_tracking: bool | None = None
    cycle_avg_length: int | None = Field(default=None, ge=20, le=45)
    sync_to_work_calendar: bool | None = None
    mask_shared_titles: bool | None = None
