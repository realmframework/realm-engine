"""Strict Pydantic v2 contracts for REALM Agentic Harness Core (tool loop, checkpoints, hooks, worktrees)."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from core.contracts import StrictModel

PlanStepStatus = Literal["pending", "in_progress", "done", "skipped", "failed"]
HookEventKind = Literal["pre_tool", "post_tool", "on_stop"]
HookActionKind = Literal["deny", "warn", "verify_preset", "require_verify"]


class PlanStep(StrictModel):
    title: str = Field(..., min_length=1, max_length=140)
    status: PlanStepStatus = "pending"


class ToolCallSpec(StrictModel):
    id: str = Field(..., min_length=1, max_length=64)
    name: str = Field(..., min_length=1, max_length=64)
    arguments: dict[str, object] = Field(default_factory=dict)


class ToolResult(StrictModel):
    call_id: str = Field(..., min_length=1, max_length=64)
    name: str = Field(..., min_length=1, max_length=64)
    tier: Literal["tier_1", "tier_2", "tier_3"] = "tier_1"
    ok: bool = True
    output: str = Field(default="", max_length=8000)
    diff: str = Field(default="", max_length=8000)
    spool_path: str = Field(default="", max_length=240)
    duration_ms: int = Field(default=0, ge=0)


class CheckpointFileSnap(StrictModel):
    rel_path: str = Field(..., min_length=1, max_length=320)
    existed: bool = True
    before_content: str = ""


class TurnCheckpoint(StrictModel):
    id: str = Field(..., min_length=1, max_length=48)
    area: str = Field(..., min_length=1, max_length=120)
    run_id: str = Field(default="", max_length=48)
    created_at: str = Field(default="", max_length=64)
    summary: str = Field(default="", max_length=240)
    files: list[CheckpointFileSnap] = Field(default_factory=list, max_length=40)


class HarnessHookRule(StrictModel):
    id: str = Field(..., min_length=1, max_length=48)
    label: str = Field(..., min_length=1, max_length=120)
    event: HookEventKind = "pre_tool"
    tool_pattern: str = Field(default="*", max_length=80)
    path_pattern: str = Field(default="", max_length=140)
    command_pattern: str = Field(default="", max_length=160)
    action: HookActionKind = "warn"
    preset_id: str = Field(default="", max_length=64)
    enabled: bool = True
    builtin: bool = False


class HarnessHookCreate(StrictModel):
    label: str = Field(..., min_length=1, max_length=120)
    event: HookEventKind = "pre_tool"
    tool_pattern: str = Field(default="*", max_length=80)
    path_pattern: str = Field(default="", max_length=140)
    command_pattern: str = Field(default="", max_length=160)
    action: HookActionKind = "warn"
    preset_id: str = Field(default="", max_length=64)
    enabled: bool = True


class HarnessHookToggle(StrictModel):
    enabled: bool


class HarnessHooksState(StrictModel):
    schema_version: int = 1
    rules: list[HarnessHookRule] = Field(default_factory=list, max_length=64)


class HarnessHistoryTurn(StrictModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., max_length=12_000)


class HarnessRunRequest(StrictModel):
    goal: str = Field(..., min_length=1, max_length=6000)
    agent_id: str | None = Field(default=None, max_length=64)
    provider: str | None = Field(default=None, max_length=32)
    model: str | None = Field(default=None, max_length=120)
    max_steps: int = Field(default=12, ge=1, le=24)
    auto_verify: bool = True
    use_worktree: bool = False
    sandbox_mode: Literal["off", "auto", "docker", "sbx"] = "off"
    verify_specs: bool = False
    spec_req_ids: list[str] = Field(default_factory=list, max_length=12)
    open_file: str = Field(default="", max_length=320)
    history: list[HarnessHistoryTurn] = Field(default_factory=list, max_length=16)


class HarnessSpecVerifyRequest(StrictModel):
    req_ids: list[str] = Field(default_factory=list, max_length=12)
    edited_files: list[str] = Field(default_factory=list, max_length=24)


class HarnessApproveRequest(StrictModel):
    approved: bool = True
    call_id: str = Field(default="", max_length=64)
    token: str = Field(default="", max_length=64)


class HarnessRulesTrustRequest(StrictModel):
    area: str = Field(..., min_length=1, max_length=120)
    trusted: bool = True
