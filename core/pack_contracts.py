"""Strict Pydantic v2 contracts for declarative .realm-pack.zip Blueprint Packs & Skill Synthesis."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from core.contracts import StrictModel

SkillSourceKind = Literal["brief", "chat", "workflow"]


class SkillSynthesizeRequest(StrictModel):
    source_kind: SkillSourceKind = "brief"
    title: str = Field(default="", max_length=120)
    content: str = Field(default="", max_length=24_000)
    workflow_id: str = Field(default="", max_length=64)
    realm_classes: list[str] = Field(default_factory=list, max_length=6)


class BlueprintPackManifest(StrictModel):
    schema_version: int = 1
    pack_id: str = Field(..., pattern=r"^[a-z0-9][a-z0-9_-]{1,47}$")
    name: str = Field(..., min_length=1, max_length=80)
    description: str = Field(default="", max_length=300)
    author: str = Field(default="", max_length=80)
    created_at: str = Field(default="", max_length=64)
    modules: list[str] = Field(default_factory=list, max_length=16)
    agent_ids: list[str] = Field(default_factory=list, max_length=32)
    skill_slugs: list[str] = Field(default_factory=list, max_length=40)
    workflow_ids: list[str] = Field(default_factory=list, max_length=24)


class PackExportRequest(StrictModel):
    name: str = Field(..., min_length=2, max_length=80)
    description: str = Field(default="", max_length=300)
    author: str = Field(default="", max_length=80)
    modules: list[str] = Field(default_factory=list, max_length=16)
    agent_ids: list[str] = Field(default_factory=list, max_length=32)
    skill_slugs: list[str] = Field(default_factory=list, max_length=40)
    workflow_ids: list[str] = Field(default_factory=list, max_length=24)
