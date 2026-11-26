"""Strict Pydantic v2 persisted user preference mixins (model & voice selection on disk)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ReasoningEffort = Literal["low", "medium", "high", "max"]

class BudgetLimits(BaseModel):
    model_config = ConfigDict(strict=True)
    daily_cloud_request_limit: int = Field(default=50, ge=0, le=100_000)
    daily_budget_usd_limit: float = Field(default=1.0, ge=0, allow_inf_nan=False)


class ModelVoicePrefs(BaseModel):
    model_config = ConfigDict(strict=True)
    preferred_provider: str = Field(default="", max_length=32)
    preferred_model: str = Field(default="", max_length=160)
    preferred_tts_model: str = Field(default="", max_length=120)
    preferred_tts_voice: str = Field(default="", max_length=120)
    default_answer_format: str = Field(default="", max_length=64)
