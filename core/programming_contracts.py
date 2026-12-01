"""Strict Pydantic v2 contracts for Programming Studio (Warrior + Mage) & REALM v2.0 DECISIONS/."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from core.autonomy import ActionTier, AutonomyCeiling
from core.contracts import StrictModel

DecisionStatus = Literal["active", "superseded"]
PresetKind = Literal["test", "lint", "typecheck", "build"]


class RealmDecision(StrictModel):
    """Official REALM v2.0 DECISIONS/ record (4 fields, append-only, never deleted)."""

    id: str = Field(..., pattern=r"^DEC-\d{3,5}$")
    date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    subject: str = Field(..., min_length=2, max_length=160)
    what_decided: str = Field(..., min_length=4, max_length=1200)
    rests_on: str = Field(..., min_length=4, max_length=1200)
    reverses_if: str = Field(..., min_length=4, max_length=800)
    review_date: str = Field(default="", max_length=64)
    status: DecisionStatus = "active"
    supersedes_id: str = Field(default="", max_length=20)
    superseded_by: str = Field(default="", max_length=20)
    file_name: str = Field(default="", max_length=160)
    created_at: str = Field(default="", max_length=64)


class RunnerPreset(StrictModel):
    id: str = Field(..., min_length=1, max_length=40)
    name: str = Field(..., min_length=1, max_length=80)
    command: list[str] = Field(..., min_length=1, max_length=12)
    display: str = Field(..., min_length=1, max_length=160)
    kind: PresetKind = "test"
    tier: ActionTier = "tier_1"


class RunRecord(StrictModel):
    id: str = Field(..., min_length=1, max_length=40)
    preset_id: str = Field(..., min_length=1, max_length=40)
    command_display: str = Field(..., min_length=1, max_length=200)
    tier: ActionTier = "tier_1"
    exit_code: int = 0
    duration_ms: int = Field(default=0, ge=0)
    output_tail: str = Field(default="", max_length=12000)
    ran_at: str = Field(default="", max_length=64)
    approved_by_player: bool = False


class ProgrammingState(StrictModel):
    schema_version: int = 1
    next_dec_seq: int = Field(default=1, ge=1, le=99999)
    runs: list[RunRecord] = Field(default_factory=list, max_length=40)
    decisions: list[RealmDecision] = Field(default_factory=list, max_length=300)


class RunPresetRequest(StrictModel):
    preset_id: str = Field(..., min_length=1, max_length=40)
    approved: bool = False
    agent_id: str = Field(default="", max_length=64)


class GitCommitRequest(StrictModel):
    message: str = Field(..., min_length=3, max_length=200)
    approved: bool = False
    agent_id: str = Field(default="", max_length=64)
    stage_all: bool = True


class GitPathRequest(StrictModel):
    path: str = Field(default="", max_length=400)
    all: bool = False


class GitSyncRequest(StrictModel):
    action: Literal["fetch", "pull", "push"]
    approved: bool = False


class DecisionCreateRequest(StrictModel):
    subject: str = Field(..., min_length=2, max_length=160)
    what_decided: str = Field(..., min_length=4, max_length=1200)
    rests_on: str = Field(..., min_length=4, max_length=1200)
    reverses_if: str = Field(..., min_length=4, max_length=800)
    review_date: str = Field(default="", max_length=64)
    supersedes_id: str = Field(default="", max_length=20)


class AutonomyPatchRequest(StrictModel):
    scope: str = Field(default="workspace", max_length=80)
    new_ceiling: AutonomyCeiling
    evidence: str = Field(default="", max_length=800)
    note: str = Field(default="", max_length=400)
