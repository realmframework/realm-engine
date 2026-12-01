"""Strict Pydantic v2 contracts for Opt-In Messaging Channels Bridge (Phase 6E · Cleric)."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from core.contracts import StrictModel

ChannelKind = Literal["shortcut", "telegram", "signal", "whatsapp", "webhook", "simulator", "companion"]
CaptureTarget = Literal["health", "work_task", "codex_note"]
CaptureStatus = Literal["pending", "applied", "dismissed"]


class ParsedCaptureAction(StrictModel):
    target: CaptureTarget
    summary: str = Field(..., min_length=1, max_length=240)
    data: dict[str, object] = Field(default_factory=dict)


class ChannelCaptureItem(StrictModel):
    id: str = Field(..., min_length=1, max_length=40)
    channel: ChannelKind = "webhook"
    sender: str = Field(default="Mobile", max_length=80)
    chat_id: str = Field(default="", max_length=80)
    raw_text: str = Field(..., min_length=1, max_length=4000)
    parsed_actions: list[ParsedCaptureAction] = Field(default_factory=list, max_length=12)
    status: CaptureStatus = "pending"
    result_note: str = Field(default="", max_length=400)
    external_reach: bool = True
    created_at: str = Field(default="", max_length=64)


class ChannelBridgeConfig(StrictModel):
    webhook_enabled: bool = True
    auto_apply_captures: bool = False
    inbox_subfolder: str = Field(default="inbox", max_length=80)
    telegram_enabled: bool = False
    telegram_allowed_chat_ids: list[str] = Field(default_factory=list, max_length=32)
    telegram_last_update_id: int = Field(default=0, ge=0)


class ChannelBridgeState(StrictModel):
    schema_version: int = 1
    config: ChannelBridgeConfig = Field(default_factory=ChannelBridgeConfig)
    items: list[ChannelCaptureItem] = Field(default_factory=list, max_length=120)


class ChannelConfigPatch(StrictModel):
    webhook_enabled: bool | None = None
    auto_apply_captures: bool | None = None
    inbox_subfolder: str | None = Field(default=None, max_length=80)
    telegram_enabled: bool | None = None
    telegram_allowed_chat_ids: list[str] | None = Field(default=None, max_length=32)


class ChannelCaptureRequest(StrictModel):
    text: str = Field(..., min_length=1, max_length=4000)
    channel: ChannelKind = "shortcut"
    sender: str = Field(default="Mobile", max_length=80)
    chat_id: str = Field(default="", max_length=80)


class TelegramTokenRequest(StrictModel):
    bot_token: str = Field(default="", max_length=240)


class TelegramReplyRequest(StrictModel):
    chat_id: str = Field(..., min_length=1, max_length=80)
    text: str = Field(..., min_length=1, max_length=2000)
    approved: bool = False
