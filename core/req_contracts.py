"""Strict Pydantic v2 contracts for Requirements Engineering Studio (Mage + Hunter)."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from core.contracts import StrictModel

ReqKind = Literal["functional", "nfr", "constraint", "epic"]
MoscowPriority = Literal["must", "should", "could", "wont"]
ReqStatus = Literal["draft", "review", "approved", "implemented", "verified", "deprecated"]


class AcceptanceCriterion(StrictModel):
    id: str = Field(..., min_length=1, max_length=40)
    scenario: str = Field(..., min_length=1, max_length=160)
    given: str = Field(..., min_length=1, max_length=400)
    when: str = Field(..., min_length=1, max_length=400)
    then: str = Field(..., min_length=1, max_length=400)


class RequirementItem(StrictModel):
    id: str = Field(..., pattern=r"^REQ-\d{3,5}$")
    title: str = Field(..., min_length=2, max_length=160)
    kind: ReqKind = "functional"
    priority: MoscowPriority = "must"
    status: ReqStatus = "draft"
    statement: str = Field(..., min_length=4, max_length=2000)
    rationale: str = Field(default="", max_length=800)
    stakeholder: str = Field(default="", max_length=100)
    parent_id: str = Field(default="", max_length=20)
    acceptance: list[AcceptanceCriterion] = Field(default_factory=list, max_length=20)
    linked_docs: list[str] = Field(default_factory=list, max_length=20)
    linked_tasks: list[str] = Field(default_factory=list, max_length=20)
    test_ref: str = Field(default="", max_length=200)
    tags: list[str] = Field(default_factory=list, max_length=16)
    created_at: str = Field(default="", max_length=64)
    updated_at: str = Field(default="", max_length=64)


class BaselineEntry(StrictModel):
    id: str = Field(..., min_length=1, max_length=20)
    title: str = Field(..., min_length=1, max_length=160)
    priority: MoscowPriority = "must"
    status: ReqStatus = "draft"
    statement: str = Field(default="", max_length=2000)


class RequirementBaseline(StrictModel):
    id: str = Field(..., min_length=1, max_length=40)
    label: str = Field(..., min_length=1, max_length=80)
    notes: str = Field(default="", max_length=400)
    created_at: str = Field(default="", max_length=64)
    snapshot: list[BaselineEntry] = Field(default_factory=list, max_length=500)


class RequirementsState(StrictModel):
    schema_version: int = 1
    next_seq: int = Field(default=1, ge=1, le=99999)
    project_vision: str = Field(default="", max_length=2000)
    items: list[RequirementItem] = Field(default_factory=list, max_length=500)
    baselines: list[RequirementBaseline] = Field(default_factory=list, max_length=30)


class AcceptanceCriterionInput(StrictModel):
    scenario: str = Field(..., min_length=1, max_length=160)
    given: str = Field(..., min_length=1, max_length=400)
    when: str = Field(..., min_length=1, max_length=400)
    then: str = Field(..., min_length=1, max_length=400)


class RequirementUpsertRequest(StrictModel):
    id: str = Field(default="", max_length=20)
    title: str = Field(..., min_length=2, max_length=160)
    kind: ReqKind = "functional"
    priority: MoscowPriority = "must"
    status: ReqStatus = "draft"
    statement: str = Field(..., min_length=4, max_length=2000)
    rationale: str = Field(default="", max_length=800)
    stakeholder: str = Field(default="", max_length=100)
    parent_id: str = Field(default="", max_length=20)
    acceptance: list[AcceptanceCriterionInput] = Field(default_factory=list, max_length=20)
    linked_docs: list[str] = Field(default_factory=list, max_length=20)
    test_ref: str = Field(default="", max_length=200)
    tags: list[str] = Field(default_factory=list, max_length=16)


class RequirementStatusPatch(StrictModel):
    status: ReqStatus


class BaselineCreateRequest(StrictModel):
    label: str = Field(..., min_length=1, max_length=80)
    notes: str = Field(default="", max_length=400)


class VisionUpdateRequest(StrictModel):
    project_vision: str = Field(default="", max_length=2000)
