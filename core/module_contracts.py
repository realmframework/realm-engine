"""Shared Pydantic v2 contracts for the REALM self-contained Module Registry."""

from typing import Literal

from pydantic import Field

from core.contracts import StrictModel

ModuleStatus = Literal["ready", "coming_soon"]
ModuleMaturity = Literal["studio", "labs"]
ModulePrivacy = Literal["standard", "local_only"]
RealmClass = Literal["", "warrior", "mage", "cleric", "hunter", "bard"]


class CoreCapability(StrictModel):
    id: str = Field(..., min_length=1, max_length=40)
    name: str = Field(..., min_length=1, max_length=80)
    summary: str = Field(..., min_length=1, max_length=180)


class ModuleManifest(StrictModel):
    id: str = Field(..., pattern=r"^[a-z0-9_]{2,40}$")
    name: str = Field(..., min_length=1, max_length=80)
    category: Literal["productivity", "automation", "engineering", "learning", "life", "growth"]
    tagline: str = Field(..., min_length=1, max_length=160)
    description: str = Field(..., min_length=1, max_length=400)
    status: ModuleStatus = "ready"
    maturity: ModuleMaturity = "studio"
    recommended_class: RealmClass = ""
    privacy_default: ModulePrivacy = "standard"
    rail_sections: list[str] = Field(default_factory=list)
    bottom_tools: list[str] = Field(default_factory=list)
    capabilities: list[str] = Field(default_factory=list)


class ModulePreference(StrictModel):
    enabled: bool = False
    bound_agent_id: str = Field(default="", max_length=64)


class ModulesState(StrictModel):
    schema_version: int = 1
    modules: dict[str, ModulePreference] = Field(default_factory=dict)


class ModuleUpdateRequest(StrictModel):
    enabled: bool | None = None
    bound_agent_id: str | None = Field(default=None, max_length=64)


class ModulesPresetRequest(StrictModel):
    enabled_ids: list[str] = Field(default_factory=list, max_length=32)
