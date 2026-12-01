"""Shared Pydantic v2 contracts for Skills (SKILL.md), MCP Client Hub & A2A Delegation."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from core.contracts import StrictModel

McpTransport = Literal["stdio", "http"]
ToolPolicy = Literal["allow", "ask", "block"]
HandoffMode = Literal["auto", "dry_run"]


class SkillSpec(StrictModel):
    slug: str = Field(..., pattern=r"^[a-z0-9][a-z0-9_-]{1,47}$")
    name: str = Field(..., min_length=1, max_length=80)
    description: str = Field(default="", max_length=240)
    triggers: list[str] = Field(default_factory=list, max_length=20)
    realm_classes: list[str] = Field(default_factory=list, max_length=6)
    required_modules: list[str] = Field(default_factory=list, max_length=12)
    allowed_tools: list[str] = Field(default_factory=list, max_length=24)
    enabled: bool = True
    body: str = Field(default="", max_length=20_000)
    path: str = Field(default="", max_length=400)


class SkillUpsertRequest(StrictModel):
    slug: str = Field(default="", max_length=64)
    name: str = Field(..., min_length=1, max_length=80)
    description: str = Field(default="", max_length=240)
    triggers: list[str] = Field(default_factory=list, max_length=20)
    realm_classes: list[str] = Field(default_factory=list, max_length=6)
    required_modules: list[str] = Field(default_factory=list, max_length=12)
    allowed_tools: list[str] = Field(default_factory=list, max_length=24)
    enabled: bool = True
    body: str = Field(default="", max_length=20_000)


class SkillToggleRequest(StrictModel):
    enabled: bool
class SkillTestRequest(StrictModel):
    query: str = Field(..., min_length=1, max_length=2000)
    realm_class: str = Field(default="", max_length=24)
class McpToolInfo(StrictModel):
    name: str = Field(..., min_length=1, max_length=120)
    description: str = Field(default="", max_length=500)
    input_schema: dict[str, object] = Field(default_factory=dict)
    policy: ToolPolicy = "ask"


class McpServerConfig(StrictModel):
    id: str = Field(..., pattern=r"^[a-z0-9][a-z0-9_-]{1,47}$")
    name: str = Field(..., min_length=1, max_length=80)
    transport: McpTransport = "stdio"
    command: str = Field(default="", max_length=240)
    args: list[str] = Field(default_factory=list, max_length=32)
    url: str = Field(default="", max_length=400)
    auth_env_var: str = Field(default="", max_length=80)
    enabled: bool = True
    default_policy: ToolPolicy = "ask"
    tool_policies: dict[str, ToolPolicy] = Field(default_factory=dict)
    discovered_tools: list[McpToolInfo] = Field(default_factory=list, max_length=120)
    last_tested_at: str = Field(default="", max_length=64)
    last_error: str = Field(default="", max_length=300)


class McpHubState(StrictModel):
    schema_version: int = 1
    servers: list[McpServerConfig] = Field(default_factory=list, max_length=40)


class McpServerUpsertRequest(StrictModel):
    id: str = Field(default="", max_length=64)
    name: str = Field(..., min_length=1, max_length=80)
    transport: McpTransport = "stdio"
    command: str = Field(default="", max_length=240)
    args: list[str] = Field(default_factory=list, max_length=32)
    url: str = Field(default="", max_length=400)
    auth_env_var: str = Field(default="", max_length=80)
    enabled: bool = True
    default_policy: ToolPolicy = "ask"


class McpImportJsonRequest(StrictModel):
    raw_json: str = Field(..., min_length=2, max_length=40_000)


class McpToolPolicyPatch(StrictModel):
    tool_name: str = Field(..., min_length=1, max_length=120)
    policy: ToolPolicy


class McpToolCallRequest(StrictModel):
    tool_name: str = Field(..., min_length=1, max_length=120)
    arguments: dict[str, object] = Field(default_factory=dict)
    approved: bool = False
    agent_id: str = Field(default="", max_length=64)


class A2AAgentCard(StrictModel):
    protocol_version: str = "0.2"
    id: str = Field(..., min_length=1, max_length=64)
    name: str = Field(..., min_length=1, max_length=80)
    description: str = Field(default="", max_length=400)
    realm_class: str = Field(default="", max_length=24)
    url: str = Field(default="", max_length=240)
    capabilities: dict[str, bool] = Field(default_factory=dict)
    skills: list[dict[str, str]] = Field(default_factory=list, max_length=40)
    default_input_modes: list[str] = Field(default_factory=lambda: ["text/plain", "text/markdown"])
    default_output_modes: list[str] = Field(default_factory=lambda: ["text/markdown", "application/json"])


class A2ADelegationRule(StrictModel):
    from_agent: str = Field(..., min_length=1, max_length=64)
    to_agent: str = Field(..., min_length=1, max_length=64)
    allowed: bool = True


class A2AHandoffRecord(StrictModel):
    id: str = Field(..., min_length=1, max_length=40)
    from_agent: str = Field(..., min_length=1, max_length=64)
    to_agent: str = Field(..., min_length=1, max_length=64)
    to_class: str = Field(default="", max_length=24)
    task: str = Field(..., min_length=1, max_length=2000)
    mode: HandoffMode = "auto"
    status: Literal["completed", "dry_run", "blocked", "error"] = "completed"
    matched_skills: list[str] = Field(default_factory=list, max_length=16)
    output: str = Field(default="", max_length=12_000)
    created_at: str = Field(default="", max_length=64)


class A2AState(StrictModel):
    schema_version: int = 1
    rules: list[A2ADelegationRule] = Field(default_factory=list, max_length=200)
    handoffs: list[A2AHandoffRecord] = Field(default_factory=list, max_length=60)


class A2ARulePatch(StrictModel):
    from_agent: str = Field(..., min_length=1, max_length=64)
    to_agent: str = Field(..., min_length=1, max_length=64)
    allowed: bool


class A2ADelegateRequest(StrictModel):
    from_agent: str = Field(..., min_length=1, max_length=64)
    to_agent: str = Field(..., min_length=1, max_length=64)
    task: str = Field(..., min_length=2, max_length=2000)
    mode: HandoffMode = "auto"
