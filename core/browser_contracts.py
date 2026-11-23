"""Strict Pydantic v2 contracts for Built-In Browser & Web Pilot (Hunter + Reach)."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from core.contracts import StrictModel

BrowserInteractKind = Literal["click", "type", "key", "scroll"]
BrowserNavAction = Literal["back", "forward", "reload"]


class BrowserBookmark(StrictModel):
    id: str = Field(..., min_length=1, max_length=40)
    title: str = Field(..., min_length=1, max_length=160)
    url: str = Field(..., min_length=4, max_length=500)
    created_at: str = Field(default="", max_length=64)


class BrowserHistoryItem(StrictModel):
    url: str = Field(..., min_length=4, max_length=500)
    title: str = Field(default="", max_length=200)
    visited_at: str = Field(default="", max_length=64)


class BrowserPilotState(StrictModel):
    schema_version: int = 1
    bookmarks: list[BrowserBookmark] = Field(default_factory=list, max_length=60)
    history: list[BrowserHistoryItem] = Field(default_factory=list, max_length=60)


class BrowserNavigateRequest(StrictModel):
    url: str = Field(..., min_length=4, max_length=500)


class BrowserInteractRequest(StrictModel):
    kind: BrowserInteractKind
    x: int = Field(default=0, ge=0, le=4000)
    y: int = Field(default=0, ge=0, le=4000)
    text: str = Field(default="", max_length=1000)
    key: str = Field(default="", max_length=40)
    delta_y: int = Field(default=420, ge=-4000, le=4000)
    approved: bool = False
    agent_id: str = Field(default="", max_length=64)


class BrowserClipRequest(StrictModel):
    filename: str = Field(default="", max_length=120)


class BookmarkCreateRequest(StrictModel):
    title: str = Field(..., min_length=1, max_length=160)
    url: str = Field(..., min_length=4, max_length=500)
