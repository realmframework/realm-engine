"""Shared Pydantic v2 contracts for Living Memory (USER.md / MEMORY.md), Curation & Heartbeat."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from core.contracts import StrictModel
from core.module_contracts import RealmClass

MemoryTarget = Literal["user", "workspace"]
ProposalStatus = Literal["pending", "approved", "dismissed"]
BriefingSeverity = Literal["info", "attention", "urgent"]


class MemoryProposal(StrictModel):
    id: str = Field(..., min_length=1, max_length=64)
    target: MemoryTarget = "workspace"
    area: str = Field(default="", max_length=64)
    text: str = Field(..., min_length=1, max_length=500)
    source: str = Field(default="", max_length=120)
    created_at: str = Field(..., min_length=1, max_length=64)
    status: ProposalStatus = "pending"


class BriefingItem(StrictModel):
    id: str = Field(..., min_length=1, max_length=64)
    dedupe_key: str = Field(default="", max_length=120)
    realm_class: RealmClass = "cleric"
    severity: BriefingSeverity = "info"
    title: str = Field(..., min_length=1, max_length=140)
    summary: str = Field(..., min_length=1, max_length=500)
    action_kind: str = Field(default="", max_length=40)
    action_label: str = Field(default="", max_length=60)
    action_payload: str = Field(default="", max_length=160)
    secondary_action_kind: str = Field(default="", max_length=40)
    secondary_action_label: str = Field(default="", max_length=60)
    created_at: str = Field(..., min_length=1, max_length=64)
    read: bool = False
    dismissed: bool = False


class MemoryConfig(StrictModel):
    inject_into_prompts: bool = True
    max_prompt_chars: int = Field(default=4000, ge=500, le=12000)


class HeartbeatConfig(StrictModel):
    enabled: bool = True
    interval_minutes: int = Field(default=60, ge=5, le=1440)
    check_work_deadlines: bool = True
    check_daily_reflection: bool = True
    check_memory_curation: bool = True
    last_tick_at: str = Field(default="", max_length=64)


class MemoryHubState(StrictModel):
    schema_version: int = 1
    config: MemoryConfig = Field(default_factory=MemoryConfig)
    heartbeat: HeartbeatConfig = Field(default_factory=HeartbeatConfig)
    proposals: list[MemoryProposal] = Field(default_factory=list, max_length=60)
    briefings: list[BriefingItem] = Field(default_factory=list, max_length=80)


class MemoryDocUpdate(StrictModel):
    content: str = Field(default="", max_length=40000)


class DailyAppendRequest(StrictModel):
    entry: str = Field(..., min_length=1, max_length=2000)


class MemoryProposalCreate(StrictModel):
    target: MemoryTarget = "workspace"
    text: str = Field(..., min_length=1, max_length=500)
    area: str = Field(default="", max_length=64)
    source: str = Field(default="manual", max_length=120)


class MemoryConfigPatch(StrictModel):
    inject_into_prompts: bool | None = None
    max_prompt_chars: int | None = Field(default=None, ge=500, le=12000)


class HeartbeatConfigPatch(StrictModel):
    enabled: bool | None = None
    interval_minutes: int | None = Field(default=None, ge=5, le=1440)
    check_work_deadlines: bool | None = None
    check_daily_reflection: bool | None = None
    check_memory_curation: bool | None = None
