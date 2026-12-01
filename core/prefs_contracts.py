"""Strict Pydantic v2 persisted user preference models."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from core.visual_identity import (
    AuraOverride,
    TouchOverride,
    canonical_agent_id,
    canonical_theme_id,
)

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


class AppearancePrefs(ModelVoicePrefs):
    theme_mode: Literal["system", "dark", "light"] = "system"
    theme_accent: str = Field(default="#4BB8E8", pattern=r"^#[0-9A-Fa-f]{6}$")
    theme_glow: str = Field(default="#6366F1", pattern=r"^#[0-9A-Fa-f]{6}$")
    theme_selection: str = Field(default="", max_length=32, pattern=r"^[a-z0-9_]*$")
    ambient_effects: bool = True
    atmosphere_override: AuraOverride = ""
    surface_override: TouchOverride = ""
    sync_agent_palette: bool = True
    sync_terminal_theme: bool = True
    reading_font: Literal["default", "legible", "dyslexic"] = "default"
    reading_scale: Literal["sm", "md", "lg", "xl"] = "md"
    reading_width: Literal["narrow", "standard", "wide"] = "standard"
    high_contrast_focus: bool = False
    reduce_motion: bool = False

    @field_validator("theme_selection", mode="before")
    @classmethod
    def migrate_theme_selection(cls, value: object) -> object:
        return canonical_theme_id(value.strip().lower()) if isinstance(value, str) else value

    @field_validator("active_agent", check_fields=False)
    @classmethod
    def migrate_active_agent(cls, value: str) -> str:
        return canonical_agent_id(value)
