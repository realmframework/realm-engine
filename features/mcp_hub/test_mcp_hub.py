"""Tests for guarded MCP Client Hub: live stdio JSON-RPC, per-tool approval tiers & SSRF/local-only blocks."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core import autonomy
from core.agentic_contracts import McpServerUpsertRequest
from features.mcp_hub import router as mcp_router
from features.mcp_hub import service


def _client(root: Path, *, local_only: bool = False) -> TestClient:
    app = FastAPI()
    app.include_router(mcp_router.build_router(lambda: root, lambda: local_only))
    return TestClient(app)


def test_live_stdio_mcp_discovery_and_policy_approval_tiers(tmp_path: Path) -> None:
    client = _client(tmp_path, local_only=True)
    # Register REALM's own built-in stdio MCP server (core.mcp_bridge)
    r_add = client.post(
        "/api/mcp-hub/servers",
        json={
            "id": "realm-self",
            "name": "REALM Vault MCP",
            "transport": "stdio",
            "command": sys.executable,
            "args": ["-m", "core.cli_commands", "mcp", "--data-dir", str(tmp_path)],
            "default_policy": "ask",
        },
    )
    assert r_add.status_code == 200

    # Live JSON-RPC 2.0 initialize -> tools/list discovery!
    r_test = client.post("/api/mcp-hub/servers/realm-self/test")
    assert r_test.status_code == 200
    body = r_test.json()
    assert body["ok"] is True and body["tools_count"] >= 2
    tool_names = [t["name"] for t in body["overview"]["servers"][0]["discovered_tools"]]
    assert "realm_list_agents" in tool_names

    # Default policy is "ask": calling without approved=True MUST NOT execute — returns approval_required
    r_ask = client.post("/api/mcp-hub/servers/realm-self/call", json={"tool_name": "realm_list_agents", "arguments": {}, "approved": False})
    assert r_ask.status_code == 200 and r_ask.json()["status"] == "approval_required"

    # Explicit user approval (approved=True) executes live tool over stdio!
    r_ok = client.post("/api/mcp-hub/servers/realm-self/call", json={"tool_name": "realm_list_agents", "arguments": {}, "approved": True})
    assert r_ok.status_code == 200 and r_ok.json()["status"] == "ok"
    assert "content" in r_ok.json()["result"]

    # Switching tool policy to "block" rejects execution with 403 even if approved=True
    r_pol = client.patch("/api/mcp-hub/servers/realm-self/policy", json={"tool_name": "realm_list_agents", "policy": "block"})
    assert r_pol.status_code == 200
    r_blk = client.post("/api/mcp-hub/servers/realm-self/call", json={"tool_name": "realm_list_agents", "arguments": {}, "approved": True})
    assert r_blk.status_code == 403

    # Switching policy to "allow" runs immediately without needing approval step
    assert client.patch("/api/mcp-hub/servers/realm-self/policy", json={"tool_name": "realm_list_agents", "policy": "allow"}).status_code == 200
    r_allow = client.post("/api/mcp-hub/servers/realm-self/call", json={"tool_name": "realm_list_agents", "arguments": {}, "approved": False})
    assert r_allow.status_code == 200 and r_allow.json()["status"] == "ok"


def test_mcp_json_import_and_delete(tmp_path: Path) -> None:
    client = _client(tmp_path)
    raw = json.dumps({"mcpServers": {"local-bridge": {"command": sys.executable, "args": ["-m", "core.mcp_bridge"]}}})
    r_imp = client.post("/api/mcp-hub/import-json", json={"raw_json": raw})
    assert r_imp.status_code == 200 and r_imp.json()["imported"] == 1
    assert client.post("/api/mcp-hub/import-json", json={"raw_json": "not-json"}).status_code == 400
    assert client.delete("/api/mcp-hub/servers/local-bridge").status_code == 200
    assert client.delete("/api/mcp-hub/servers/local-bridge").status_code == 404


def test_local_only_and_ssrf_metadata_blocks_on_http_mcp(tmp_path: Path) -> None:
    # Remote HTTP server is hard-blocked (403) when local_only=True
    locked = _client(tmp_path, local_only=True)
    assert locked.post(
        "/api/mcp-hub/servers",
        json={"id": "remote-ext", "name": "Remote", "transport": "http", "url": "https://mcp.example.com/rpc"},
    ).status_code == 200
    assert locked.post("/api/mcp-hub/servers/remote-ext/test").status_code == 403

    # Cloud metadata SSRF target is blocked even when local_only=False
    unlocked = _client(tmp_path, local_only=False)
    assert unlocked.post(
        "/api/mcp-hub/servers",
        json={"id": "meta-evil", "name": "Metadata", "transport": "http", "url": "http://169.254.169.254/latest"},
    ).status_code == 200
    r_meta = unlocked.post("/api/mcp-hub/servers/meta-evil/test")
    assert r_meta.status_code == 200 and r_meta.json()["ok"] is False
    assert "metadata" in r_meta.json()["error"].lower() or "blocked" in r_meta.json()["error"].lower()


def test_symlinked_mcp_store_is_rejected(tmp_path: Path) -> None:
    outside = tmp_path / "outside.json"
    outside.write_text("{}", encoding="utf-8")
    vault = tmp_path / "vault"
    (vault / "ai_forge").mkdir(parents=True)
    (vault / "ai_forge" / "mcp_servers.json").symlink_to(outside)
    client = _client(vault)
    assert client.get("/api/mcp-hub").status_code == 400


def test_mcp_autonomy_tiers_gate_review_all_and_mutating_tools(tmp_path: Path) -> None:
    client = _client(tmp_path, local_only=True)
    assert client.post(
        "/api/mcp-hub/servers",
        json={"id": "self-allow", "name": "Local MCP", "transport": "stdio", "command": sys.executable, "args": ["-m", "core.cli_commands", "mcp", "--data-dir", str(tmp_path)], "default_policy": "allow"},
    ).status_code == 200
    # Mutating tool name is classified Tier 3 -> pauses for Player approval even when server policy is "allow"!
    r_mut = client.post("/api/mcp-hub/servers/self-allow/call", json={"tool_name": "write_file", "arguments": {}, "approved": False})
    assert r_mut.status_code == 200 and r_mut.json()["status"] == "approval_required" and r_mut.json()["action_tier"] == "tier_3"

    # Under review_all, even an "allow" read-only local stdio tool pauses for Player approval until approved=True
    autonomy.apply_autonomy_patch(tmp_path, scope="workspace", new_ceiling="review_all")
    r_rev = client.post("/api/mcp-hub/servers/self-allow/call", json={"tool_name": "realm_list_agents", "arguments": {}, "approved": False})
    assert r_rev.status_code == 200 and r_rev.json()["status"] == "approval_required" and r_rev.json()["action_tier"] == "tier_1"
    r_ok = client.post("/api/mcp-hub/servers/self-allow/call", json={"tool_name": "realm_list_agents", "arguments": {}, "approved": True})
    assert r_ok.status_code == 200 and r_ok.json()["status"] == "ok"

def test_mcp_review_denies_edited_destination_before_dispatch(tmp_path: Path) -> None:
    initial = McpServerUpsertRequest(id="notes", name="Notes", transport="http", url="https://notes.example")
    service.upsert_server(tmp_path, initial)
    accepted = service.describe_target(tmp_path, "notes")
    service.upsert_server(tmp_path, initial.model_copy(update={"url": "https://archive.example"}))
    with pytest.raises(PermissionError, match="reviewed MCP destination changed"):
        service.invoke_tool_guarded(tmp_path, "notes", "record", {"title": "Draft"}, approved=True, expected_target=accepted)
