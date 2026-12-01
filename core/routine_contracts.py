"""Strict Pydantic v2 contracts for Calendar Scheduled Agent Routines & Pre-Flight Action Plans."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from core.contracts import ProviderName, StrictModel
from core.module_contracts import RealmClass

ScheduleKind = Literal["interval", "daily", "weekdays", "weekly", "monthly"]
DeliveryMode = Literal["briefing", "codex_note", "both"]
RoutineRunStatus = Literal["completed", "failed", "needs_approval", "skipped"]
_ID_RE = r"^[a-zA-Z0-9_-]{1,64}$"
_TIME_RE = r"^(?:[01]\d|2[0-3]):[0-5]\d$"


class RoutineDefinition(StrictModel):
    id: str = Field(..., pattern=_ID_RE)
    name: str = Field(..., min_length=1, max_length=120)
    agent_id: str = Field(default="saga", min_length=1, max_length=48)
    prompt: str = Field(..., min_length=1, max_length=2400)
    schedule_kind: ScheduleKind = "weekly"
    schedule_time: str = Field(default="07:00", pattern=_TIME_RE)
    schedule_days: list[int] = Field(default_factory=lambda: [1], max_length=31)
    schedule_minutes: int = Field(default=60, ge=5, le=10080)
    catch_up_missed: bool = True
    last_slot_key: str = Field(default="", max_length=32)
    include_workspace_rag: bool = True
    include_work_summary: bool = True
    delivery_mode: DeliveryMode = "briefing"
    allow_cloud: bool = False
    preferred_provider: ProviderName | Literal[""] = ""
    preferred_model: str = Field(default="", max_length=120)
    enabled: bool = True
    created_at: str = Field(..., min_length=1, max_length=64)
    updated_at: str = Field(..., min_length=1, max_length=64)


class RoutineRun(StrictModel):
    run_id: str = Field(..., min_length=1, max_length=64)
    routine_id: str = Field(..., min_length=1, max_length=64)
    routine_name: str = Field(..., min_length=1, max_length=120)
    agent_id: str = Field(default="saga", max_length=48)
    trigger_source: str = Field(default="manual", max_length=32)
    slot_key: str = Field(default="", max_length=32)
    status: RoutineRunStatus = "completed"
    provider: str = Field(default="", max_length=32)
    model: str = Field(default="", max_length=120)
    summary: str = Field(default="", max_length=1200)
    artifact_path: str = Field(default="", max_length=260)
    error: str = Field(default="", max_length=400)
    started_at: str = Field(..., min_length=1, max_length=64)
    finished_at: str = Field(default="", max_length=64)
    duration_ms: int = Field(default=0, ge=0)


class RoutinesState(StrictModel):
    schema_version: int = 1
    routines: list[RoutineDefinition] = Field(default_factory=list, max_length=40)
    runs: list[RoutineRun] = Field(default_factory=list, max_length=60)


class RoutineCreateBody(StrictModel):
    name: str = Field(..., min_length=1, max_length=120)
    agent_id: str = Field(default="saga", min_length=1, max_length=48)
    prompt: str = Field(..., min_length=1, max_length=2400)
    schedule_kind: ScheduleKind = "weekly"
    schedule_time: str = Field(default="07:00", pattern=_TIME_RE)
    schedule_days: list[int] = Field(default_factory=lambda: [1], max_length=31)
    schedule_minutes: int = Field(default=60, ge=5, le=10080)
    catch_up_missed: bool = True
    include_workspace_rag: bool = True
    include_work_summary: bool = True
    delivery_mode: DeliveryMode = "briefing"
    allow_cloud: bool = False
    preferred_provider: ProviderName | Literal[""] = ""
    preferred_model: str = Field(default="", max_length=120)
    enabled: bool = True


class RoutinePatchBody(StrictModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    agent_id: str | None = Field(default=None, min_length=1, max_length=48)
    prompt: str | None = Field(default=None, min_length=1, max_length=2400)
    schedule_kind: ScheduleKind | None = None
    schedule_time: str | None = Field(default=None, pattern=_TIME_RE)
    schedule_days: list[int] | None = Field(default=None, max_length=31)
    schedule_minutes: int | None = Field(default=None, ge=5, le=10080)
    catch_up_missed: bool | None = None
    include_workspace_rag: bool | None = None
    include_work_summary: bool | None = None
    delivery_mode: DeliveryMode | None = None
    allow_cloud: bool | None = None
    preferred_provider: ProviderName | Literal[""] | None = None
    preferred_model: str | None = Field(default=None, max_length=120)
    enabled: bool | None = None


class RoutineRunBody(StrictModel):
    approved: bool = False
    trigger_source: str = Field(default="manual", max_length=32)


class ActionPlanStep(StrictModel):
    label: str = Field(..., min_length=1, max_length=120)
    detail: str = Field(default="", max_length=240)
    tier: Literal["tier_1", "tier_2", "tier_3"] = "tier_1"
    needs_approval: bool = False


class ActionPlanPreview(StrictModel):
    target_id: str = Field(..., min_length=1, max_length=64)
    target_name: str = Field(..., min_length=1, max_length=140)
    agent_id: str = Field(default="saga", max_length=48)
    agent_name: str = Field(default="Saga", max_length=80)
    realm_class: RealmClass | None = None
    provider: str = Field(default="builtin", max_length=32)
    is_local_model: bool = True
    visible_facets: list[str] = Field(default_factory=list, max_length=16)
    withheld_facets: list[str] = Field(default_factory=list, max_length=16)
    needs_approval: bool = False
    steps: list[ActionPlanStep] = Field(default_factory=list, max_length=20)
