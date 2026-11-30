"""Strict Pydantic v2 contracts for Built-In Browser & Web Pilot (Hunter + Reach)."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from core.contracts import StrictModel

BrowserInteractKind = Literal["click", "dblclick", "type", "key", "scroll"]
BrowserInteractInitiator = Literal["user", "agent"]
BrowserColorScheme = Literal["dark", "light"]
BrowserNavAction = Literal["back", "forward", "reload"]
BrowserPilotActionKind = Literal["navigate", "scroll", "click", "type", "key", "clip", "done"]
BrowserPilotStepStatus = Literal["completed", "needs_approval", "skipped", "failed"]


class BrowserBookmark(StrictModel):
    id: str = Field(..., min_length=1, max_length=40)
    title: str = Field(..., min_length=1, max_length=160)
    url: str = Field(..., min_length=4, max_length=500)
    created_at: str = Field(default="", max_length=64)


class BrowserHistoryItem(StrictModel):
    url: str = Field(..., min_length=4, max_length=500)
    title: str = Field(default="", max_length=200)
    visited_at: str = Field(default="", max_length=64)


class BrowserHistoryDeleteRequest(StrictModel):
    url: str = Field(min_length=4, max_length=500)


class BrowserPilotState(StrictModel):
    schema_version: int = 1
    bookmarks: list[BrowserBookmark] = Field(default_factory=list, max_length=60)
    history: list[BrowserHistoryItem] = Field(default_factory=list, max_length=60)


class BrowserNavigateRequest(StrictModel):
    url: str = Field(..., min_length=4, max_length=500)
    viewport_w: int = Field(default=0, ge=0, le=3840)
    viewport_h: int = Field(default=0, ge=0, le=2400)
    dpr: float = Field(default=0.0, ge=0.0, le=3.0)
    color_scheme: BrowserColorScheme | None = None
    allow_loopback: bool = False


class BrowserTabCreateRequest(StrictModel):
    url: str = Field(default="", max_length=500)
    viewport_w: int = Field(default=0, ge=0, le=3840)
    viewport_h: int = Field(default=0, ge=0, le=2400)
    dpr: float = Field(default=0.0, ge=0.0, le=3.0)
    color_scheme: BrowserColorScheme | None = None
    private: bool = False
    allow_loopback: bool = False


class BrowserResizeRequest(StrictModel):
    viewport_w: int = Field(..., ge=280, le=3840)
    viewport_h: int = Field(..., ge=240, le=2400)
    dpr: float = Field(default=1.0, ge=1.0, le=3.0)
    color_scheme: BrowserColorScheme | None = None


class BrowserNativeBoundsRequest(StrictModel):
    visible: bool = False
    x: float = Field(default=0.0, ge=0.0, le=8000.0)
    y: float = Field(default=0.0, ge=0.0, le=8000.0)
    width: float = Field(default=0.0, ge=0.0, le=8000.0)
    height: float = Field(default=0.0, ge=0.0, le=8000.0)
    color_scheme: BrowserColorScheme = "dark"


class BrowserInteractRequest(StrictModel):
    kind: BrowserInteractKind
    x: int = Field(default=0, ge=0, le=4000)
    y: int = Field(default=0, ge=0, le=4000)
    text: str = Field(default="", max_length=1000)
    key: str = Field(default="", max_length=40)
    delta_x: int = Field(default=0, ge=-4000, le=4000)
    delta_y: int = Field(default=420, ge=-4000, le=4000)
    approved: bool = False
    agent_id: str = Field(default="", max_length=64)
    initiator: BrowserInteractInitiator = "agent"
    capture: bool = True


class BrowserClipRequest(StrictModel):
    filename: str = Field(default="", max_length=120)


class BookmarkCreateRequest(StrictModel):
    title: str = Field(..., min_length=1, max_length=160)
    url: str = Field(..., min_length=4, max_length=500)


class BrowserDomTarget(StrictModel):
    index: int = Field(..., ge=1, le=60)
    tag: str = Field(..., min_length=1, max_length=24)
    label: str = Field(default="", max_length=140)
    href: str = Field(default="", max_length=300)
    x: int = Field(default=0, ge=0, le=4000)
    y: int = Field(default=0, ge=0, le=4000)


class BrowserPilotStep(StrictModel):
    step_index: int = Field(default=1, ge=1, le=20)
    action: BrowserPilotActionKind
    target_label: str = Field(default="", max_length=160)
    detail: str = Field(default="", max_length=400)
    tier: Literal["tier_1", "tier_2", "tier_3"] = "tier_1"
    status: BrowserPilotStepStatus = "completed"
    x: int = Field(default=0, ge=0, le=4000)
    y: int = Field(default=0, ge=0, le=4000)
    text: str = Field(default="", max_length=500)
    url: str = Field(default="", max_length=500)
    duration_ms: int = Field(default=0, ge=0)
    approval_token: str = Field(default="", max_length=128)


class BrowserPilotStepRequest(StrictModel):
    goal: str = Field(..., min_length=1, max_length=1000)
    start_url: str = Field(default="", max_length=500)
    step_index: int = Field(default=1, ge=1, le=8)
    max_steps: int = Field(default=5, ge=1, le=8)
    agent_id: str = Field(default="lisbeth", max_length=64)
    history: list[str] = Field(default_factory=list, max_length=12)
    approved_step: BrowserPilotStep | None = None
