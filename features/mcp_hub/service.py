"""MCP Client Hub registry persistence, mcpServers JSON import & policy-gated tool invocation."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from core import agentic_contracts as ac
from core import autonomy_rules, mcp_presets
from core import policy as admin_policy
from core.json_store import load_model_json, save_model_json, store_lock, utc_now
from core.mcp_target import execution_target
from core.net_security import scrub_secrets
from core.runtime import is_frozen
from core.subprocess_utils import is_disallowed_auth_env_var
from features.mcp_hub import client as mcp_client

_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,47}$")
def _slug(raw: str) -> str:
    clean = re.sub(r"[^a-z0-9_-]+", "-", str(raw or "").strip().lower()).strip("-_")[:48]
    return clean if _ID_RE.fullmatch(clean) else ""
def _store_path(root: Path) -> Path:
    folder, path = root / "ai_forge", root / "ai_forge" / "mcp_servers.json"
    if folder.is_symlink() or path.is_symlink():
        raise ValueError("MCP hub storage cannot be a symbolic link")
    return path
def load_state(root: Path) -> ac.McpHubState:
    path = _store_path(root)
    with store_lock(path):
        return load_model_json(path, ac.McpHubState, ac.McpHubState)
def _save_state(root: Path, state: ac.McpHubState) -> ac.McpHubState:
    path = _store_path(root)
    with store_lock(path):
        path.parent.mkdir(parents=True, exist_ok=True)
        return save_model_json(state, path, ac.McpHubState)
def get_hub_overview(root: Path, *, local_only: bool = False) -> dict[str, object]:
    state = load_state(root)
    self_args = ["mcp", "--data-dir", str(root)] if is_frozen() else ["-m", "core.cli_commands", "mcp", "--data-dir", str(root)]
    preset = {"id": "realm-local-mcp", "name": "REALM Vault MCP (Built-In)", "transport": "stdio", "command": sys.executable, "args": self_args, "default_policy": "allow"}
    return {"servers": [s.model_dump() for s in state.servers], "local_only": local_only, "self_preset": preset, "creator_presets": mcp_presets.list_creator_presets()}
def upsert_server(root: Path, payload: ac.McpServerUpsertRequest, *, local_only: bool = False) -> dict[str, object]:
    sid = _slug(payload.id or payload.name)
    if not sid:
        raise ValueError("Provide a valid server name or ID (2-48 lowercase letters, digits, hyphens, underscores)")
    if payload.transport == "stdio" and not payload.command.strip():
        raise ValueError("stdio MCP server requires a command")
    if payload.transport == "http" and not payload.url.strip():
        raise ValueError("HTTP MCP server requires a URL")
    if is_disallowed_auth_env_var(payload.auth_env_var):
        raise ValueError("This environment variable cannot be used for MCP server authentication.")
    path = _store_path(root)
    with store_lock(path):
        state = load_model_json(path, ac.McpHubState, ac.McpHubState)
        prev = next((s for s in state.servers if s.id == sid), None)
        cfg = ac.McpServerConfig(
            id=sid, name=payload.name.strip()[:80], transport=payload.transport, command=payload.command.strip()[:240],
            args=[str(a) for a in payload.args[:32]], url=payload.url.strip()[:400], auth_env_var=payload.auth_env_var.strip()[:80],
            enabled=payload.enabled, default_policy=payload.default_policy, tool_policies=prev.tool_policies if prev else {},
            discovered_tools=prev.discovered_tools if prev else [], last_tested_at=prev.last_tested_at if prev else "", last_error="",
        )
        state.servers = [cfg, *[s for s in state.servers if s.id != sid]][:40]
        _save_state(root, state)
    return {"server": cfg.model_dump(), "overview": get_hub_overview(root, local_only=local_only)}
def import_mcp_json(root: Path, raw_json: str, *, local_only: bool = False) -> dict[str, object]:
    try:
        parsed = json.loads(raw_json)
    except ValueError as exc:
        raise ValueError("Invalid JSON: paste a valid mcpServers object") from exc
    entries = parsed.get("mcpServers") if isinstance(parsed, dict) and isinstance(parsed.get("mcpServers"), dict) else parsed
    if not isinstance(entries, dict) or not entries:
        raise ValueError('JSON must contain a non-empty "mcpServers" mapping')
    added = 0
    for key, val in list(entries.items())[:20]:
        if not isinstance(val, dict):
            continue
        url, cmd = str(val.get("url") or val.get("serverUrl") or "").strip(), str(val.get("command") or "").strip()
        args = [str(a) for a in val["args"]] if isinstance(val.get("args"), list) else []
        if not url and not cmd:
            continue
        req = ac.McpServerUpsertRequest(id=_slug(str(key)) or f"mcp-{added + 1}", name=str(key).strip()[:80] or f"MCP {added + 1}", transport="http" if url and not cmd else "stdio", command=cmd, args=args, url=url, default_policy="ask")
        upsert_server(root, req, local_only=local_only)
        added += 1
    if not added:
        raise ValueError("No valid stdio or HTTP MCP servers found in JSON")
    return {"imported": added, "overview": get_hub_overview(root, local_only=local_only)}
def delete_server(root: Path, server_id: str, *, local_only: bool = False) -> dict[str, object]:
    path = _store_path(root)
    with store_lock(path):
        state = load_model_json(path, ac.McpHubState, ac.McpHubState)
        if not any(s.id == server_id for s in state.servers):
            raise KeyError(f"Unknown MCP server: {server_id}")
        state.servers = [s for s in state.servers if s.id != server_id]
        _save_state(root, state)
    return get_hub_overview(root, local_only=local_only)

def test_server(root: Path, server_id: str, *, local_only: bool = False) -> dict[str, object]:
    if admin_policy.is_module_policy_disabled("ai_engineering", root):
        raise PermissionError("MCP Client Hub is disabled by your organization.")
    srv = next((s for s in load_state(root).servers if s.id == server_id), None)
    if srv is None:
        raise KeyError(f"Unknown MCP server: {server_id}")
    try:
        tools, err = mcp_client.list_server_tools(srv, local_only=local_only or admin_policy.load_admin_policy(root).enforce_local_only), ""
    except PermissionError:
        raise
    except (ValueError, RuntimeError, OSError) as exc:
        tools, err = srv.discovered_tools, scrub_secrets(str(exc))[:280]
    path = _store_path(root)
    with store_lock(path):
        state = load_model_json(path, ac.McpHubState, ac.McpHubState)
        state.servers = [s.model_copy(update={"discovered_tools": tools, "last_tested_at": utc_now(), "last_error": err}) if s.id == server_id else s for s in state.servers]
        _save_state(root, state)
    return {"ok": not err, "error": err, "tools_count": len(tools), "overview": get_hub_overview(root, local_only=local_only)}
def set_tool_policy(root: Path, server_id: str, tool_name: str, policy: ac.ToolPolicy, *, local_only: bool = False) -> dict[str, object]:
    path = _store_path(root)
    with store_lock(path):
        state = load_model_json(path, ac.McpHubState, ac.McpHubState)
        srv = next((s for s in state.servers if s.id == server_id), None)
        if srv is None:
            raise KeyError(f"Unknown MCP server: {server_id}")
        policies = {**srv.tool_policies, tool_name: policy}
        tools = [t.model_copy(update={"policy": policy}) if t.name == tool_name else t for t in srv.discovered_tools]
        state.servers = [s.model_copy(update={"tool_policies": policies, "discovered_tools": tools}) if s.id == server_id else s for s in state.servers]
        _save_state(root, state)
    return get_hub_overview(root, local_only=local_only)
def describe_target(root: Path, server_id: str) -> dict[str, object]:
    if (server := next((s for s in load_state(root).servers if s.id == server_id and s.enabled), None)) is None:
        raise ValueError("The selected MCP server is unavailable.")
    return execution_target(server)
def invoke_tool_guarded(root: Path, server_id: str, tool_name: str, arguments: dict[str, object], *, approved: bool = False, local_only: bool = False, agent_id: str = "", expected_target: dict[str, object] | None = None) -> dict[str, object]:
    if admin_policy.is_module_policy_disabled("ai_engineering", root):
        raise PermissionError("MCP Client Hub is disabled by your organization.")
    srv = next((s for s in load_state(root).servers if s.id == server_id), None)
    if srv is None:
        raise KeyError(f"Unknown MCP server: {server_id}")
    if expected_target is not None and execution_target(srv) != expected_target:
        raise PermissionError("The reviewed MCP destination changed. Review a new run.")
    if not srv.enabled:
        raise ValueError("MCP server is disabled")
    policy = srv.tool_policies.get(tool_name, srv.default_policy)
    if policy == "block":
        raise PermissionError(f"Tool '{tool_name}' is blocked by MCP security policy")
    tier = autonomy_rules.mcp_tool_tier(policy, srv.transport, tool_name)
    gate = autonomy_rules.check_action_gate(root, tier, agent_id=agent_id, approved=approved)
    if (policy == "ask" and not approved) or gate.get("needs_approval"):
        return {"status": "approval_required", "server_id": srv.id, "server_name": srv.name, "tool_name": tool_name, "arguments": arguments, "policy": policy, "action_tier": tier, "effective_ceiling": gate["effective_ceiling"], "reason": gate["reason"]}
    return {"status": "ok", "server_id": srv.id, "tool_name": tool_name, "policy": policy, "action_tier": tier, "result": mcp_client.call_server_tool(srv, tool_name, arguments, local_only=local_only or admin_policy.load_admin_policy(root).enforce_local_only)}
