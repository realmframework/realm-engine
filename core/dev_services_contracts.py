"""Strict Pydantic v2 contracts for 1-click Dev Services (Docker Compose, npm/pnpm/yarn, custom)."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from core.contracts import StrictModel

DevServiceKind = Literal["docker", "npm", "python", "custom"]
DevServiceSource = Literal["detected", "custom"]


class DevServiceDef(StrictModel):
    id: str = Field(..., min_length=1, max_length=120)
    name: str = Field(..., min_length=1, max_length=120)
    kind: DevServiceKind = "custom"
    cwd_rel: str = Field(default="", max_length=240)
    command: list[str] = Field(..., min_length=1, max_length=40)
    stop_command: list[str] = Field(default_factory=list, max_length=40)
    display: str = Field(..., min_length=1, max_length=400)
    url: str = Field(default="", max_length=320)
    source: DevServiceSource = "detected"
    detached: bool = False
    compose_file: str = Field(default="", max_length=240)
    compose_service: str = Field(default="", max_length=120)


class DevServiceCreateRequest(StrictModel):
    id: str = Field(default="", max_length=120)
    name: str = Field(..., min_length=1, max_length=120)
    kind: DevServiceKind = "custom"
    cwd_rel: str = Field(default="", max_length=240)
    command_text: str = Field(..., min_length=1, max_length=1000)
    stop_command_text: str = Field(default="", max_length=1000)
    url: str = Field(default="", max_length=320)
    detached: bool = False


class DevServiceActionRequest(StrictModel):
    service_id: str = Field(..., min_length=1, max_length=120)
    approved: bool = False
    name: str = Field(default="", max_length=120)
    kind: DevServiceKind = "custom"
    cwd_rel: str = Field(default="", max_length=240)
    command: list[str] = Field(default_factory=list, max_length=40)
    stop_command: list[str] = Field(default_factory=list, max_length=40)
    url: str = Field(default="", max_length=320)
    detached: bool = False
    compose_file: str = Field(default="", max_length=240)
    compose_service: str = Field(default="", max_length=120)
