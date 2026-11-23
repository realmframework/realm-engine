"""Strict Pydantic v2 contracts for the faceted Person Card & per-agent visibility controls."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from core.contracts import StrictModel
from core.module_contracts import RealmClass

PersonFacetKind = Literal["core", "work", "health", "personal", "custom"]
FacetVisibility = Literal["all", "selected", "none"]
_FACET_ID_RE = r"^[a-z0-9][a-z0-9_-]{0,47}$"
_AGENT_ID_RE = r"^[a-z0-9][a-z0-9_-]{0,47}$"


class PersonFacet(StrictModel):
    id: str = Field(..., pattern=_FACET_ID_RE)
    title: str = Field(..., min_length=1, max_length=80)
    kind: PersonFacetKind = "custom"
    content: str = Field(default="", max_length=3000)
    visibility: FacetVisibility = "selected"
    allowed_classes: list[RealmClass] = Field(default_factory=list, max_length=8)
    allowed_agent_ids: list[str] = Field(default_factory=list, max_length=32)
    local_only: bool = False
    enabled: bool = True


class PersonCardState(StrictModel):
    schema_version: int = 1
    display_name: str = Field(default="", max_length=80)
    preferred_languages: str = Field(default="", max_length=80)
    timezone_label: str = Field(default="", max_length=64)
    facets: list[PersonFacet] = Field(default_factory=list, max_length=16)


class PersonCardUpdate(StrictModel):
    display_name: str = Field(default="", max_length=80)
    preferred_languages: str = Field(default="", max_length=80)
    timezone_label: str = Field(default="", max_length=64)
    facets: list[PersonFacet] = Field(default_factory=list, max_length=16)
