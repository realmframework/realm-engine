"""Strict Pydantic v2 contracts for Opt-In External A2A Peer Discovery & Tier 3 Guarded Calls."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from core.contracts import StrictModel


class A2AExternalPeer(StrictModel):
    id: str = Field(..., min_length=1, max_length=48)
    name: str = Field(..., min_length=1, max_length=100)
    base_url: str = Field(..., min_length=8, max_length=400)
    rpc_url: str = Field(default="", max_length=400)
    description: str = Field(default="", max_length=400)
    auth_env_var: str = Field(default="", max_length=64)
    skills_count: int = Field(default=0, ge=0)
    discovered_at: str = Field(default="", max_length=64)
    last_error: str = Field(default="", max_length=280)


class A2APeerCallRecord(StrictModel):
    id: str = Field(..., min_length=1, max_length=40)
    peer_id: str = Field(..., min_length=1, max_length=48)
    peer_name: str = Field(default="", max_length=100)
    from_agent: str = Field(default="saga", max_length=64)
    task: str = Field(..., min_length=1, max_length=2000)
    status: Literal["completed", "error"] = "completed"
    output: str = Field(default="", max_length=12_000)
    external_reach: bool = True
    created_at: str = Field(default="", max_length=64)


class A2APeersState(StrictModel):
    schema_version: int = 1
    peers: list[A2AExternalPeer] = Field(default_factory=list, max_length=30)
    calls: list[A2APeerCallRecord] = Field(default_factory=list, max_length=60)


class A2APeerUpsertRequest(StrictModel):
    name: str = Field(default="", max_length=100)
    base_url: str = Field(..., min_length=8, max_length=400)
    auth_env_var: str = Field(default="", max_length=64)


class A2APeerSendRequest(StrictModel):
    from_agent: str = Field(default="saga", max_length=64)
    task: str = Field(..., min_length=1, max_length=2000)
    approved: bool = False
