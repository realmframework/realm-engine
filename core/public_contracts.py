"""Strict Pydantic v2 contracts for Headless Read-Only Public API requests."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class _StrictPublicModel(BaseModel):
    model_config = ConfigDict(strict=True)


class PublicHistoryTurn(_StrictPublicModel):
    query: str = Field(..., min_length=1, max_length=500)
    answer: str = Field(default="", max_length=1500)


class PublicAskRequest(_StrictPublicModel):
    query: str = Field(..., min_length=1, max_length=500)
    area: str | None = None
    areas: list[str] | None = None
    tag: str | None = None
    doc_id: str | None = None
    subfolder: str | None = None
    top_k: int = Field(default=5, ge=1, le=8)
    history: list[PublicHistoryTurn] = Field(default_factory=list, max_length=3)
