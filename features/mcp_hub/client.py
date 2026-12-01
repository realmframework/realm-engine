"""Security-gated MCP JSON-RPC 2.0 client supporting stdio & Streamable HTTP transports."""

from __future__ import annotations

import json
import os
import re
import subprocess
from typing import Any
from urllib.parse import urlsplit

import httpx

from core import secret_broker
from core import subprocess_utils as sub
from core.agentic_contracts import McpServerConfig, McpToolInfo
from core.http_body import identity_headers, request_capped
from core.net_security import resolve_pinned_url, scrub_secrets
from core.runtime import is_loopback_url
from core.version import APP_VERSION
from features.mcp_hub import stdio_io

_ENV_NAME_RE = re.compile(r"^[A-Z_][A-Z0-9_]{0,63}$")
_INIT_PARAMS: dict[str, object] = {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "realm-engine", "version": APP_VERSION}}


def validate_server_target(server: McpServerConfig, *, local_only: bool = False) -> tuple[str, str, str]:
    """Validate transport target & enforce local-only + SSRF boundaries. Returns (pinned_url, host_hdr, sni_host)."""
    if server.transport == "stdio":
        cmd = server.command.strip()
        if not cmd or any(ch in cmd for ch in ("\n", "\r", "\x00")) or any(any(ch in a for ch in ("\n", "\r", "\x00")) for a in server.args):
            raise ValueError("Enter a valid stdio command and arguments without control characters")
        if secret_broker.contains_secret_placeholder((cmd, server.args, server.auth_env_var)):
            raise PermissionError("Destination-bound secrets require an HTTPS/loopback HTTP MCP server origin.")
        return "", "", ""
    url = server.url.strip()
    if not url:
        raise ValueError("Enter an http:// or https:// MCP server URL")
    if secret_broker.contains_secret_placeholder(url):
        raise PermissionError("Bound secret placeholders are not allowed inside the MCP server URL.")
    if sub.is_disallowed_auth_env_var(server.auth_env_var):
        raise ValueError("This environment variable cannot be used for MCP server authentication.")
    if server.auth_env_var and urlsplit(url).scheme != "https" and not is_loopback_url(url):
        raise PermissionError("Authenticated remote MCP servers must use HTTPS.")
    if local_only and not is_loopback_url(url):
        raise PermissionError("Remote HTTP MCP servers are blocked while Local-Only Lock is ON")
    _, pinned, host_hdr, sni_host = resolve_pinned_url(url, allow_private=True, resolve_dns=True)
    return pinned, host_hdr, sni_host


def _auth_headers(server: McpServerConfig, host_hdr: str) -> tuple[dict[str, str], tuple[str, ...]]:
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream", "Host": host_hdr}
    raw_auth = server.auth_env_var.strip()
    if raw_auth and secret_broker.contains_secret_placeholder(raw_auth):
        tok, used = secret_broker.resolve_for_origin(raw_auth, server.url.strip())
        if str(tok).strip():
            headers["Authorization"] = f"Bearer {str(tok).strip()}"
        return headers, used
    if raw_auth and not sub.is_disallowed_auth_env_var(raw_auth) and _ENV_NAME_RE.fullmatch(raw_auth) and (tok := os.environ.get(raw_auth, "").strip()):
        headers["Authorization"] = f"Bearer {tok}"
    return headers, ()


def _read_stdio_messages(stdout: str) -> dict[int, dict[str, Any]]:
    by_id: dict[int, dict[str, Any]] = {}
    for raw in stdout.splitlines():
        if (line := raw.strip()).startswith("{"):
            try:
                obj = json.loads(line)
                if isinstance(obj, dict) and isinstance(obj.get("id"), int):
                    by_id[int(obj["id"])] = obj
            except ValueError:
                continue
    return by_id


def _rpc_stdio(server: McpServerConfig, method: str, params: dict[str, object], timeout: float) -> dict[str, Any]:
    if secret_broker.contains_secret_placeholder(params):
        raise PermissionError("Destination-bound secrets cannot be passed to stdio MCP tools.")
    frames = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": _INIT_PARAMS}, {"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}}, {"jsonrpc": "2.0", "id": 2, "method": method, "params": params}]
    payload = ("\n".join(json.dumps(f) for f in frames) + "\n").encode("utf-8")
    argv = sub.resolve_command_argv([server.command.strip(), *server.args])
    try:
        proc = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=sub.sanitized_subprocess_env(), **sub.hidden_popen_kwargs())
        out, err = stdio_io.communicate_capped(proc, payload, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"MCP stdio server timed out after {int(timeout)}s") from exc
    except OSError as exc:
        raise RuntimeError(f"Could not launch MCP stdio server: {scrub_secrets(str(exc))}") from exc
    reply = _read_stdio_messages(out).get(2)
    if reply is None:
        raise RuntimeError(f"MCP stdio error: {scrub_secrets((err or out or 'No JSON-RPC response received').strip())[:240]}")
    if reply.get("error"):
        raise RuntimeError(scrub_secrets(str(reply["error"].get("message") if isinstance(reply["error"], dict) else reply["error"]))[:240])
    return reply["result"] if isinstance(reply.get("result"), dict) else {"value": reply.get("result")}


def _parse_http_json(resp: httpx.Response) -> dict[str, Any]:
    text = resp.text.strip()
    if resp.headers.get("content-type", "").startswith("text/event-stream") or text.startswith("data:"):
        for ln in text.splitlines():
            if ln.startswith("data:"):
                try:
                    if isinstance(parsed := json.loads(ln[5:].strip()), dict):
                        return parsed
                except ValueError:
                    continue
    data = resp.json()
    return data if isinstance(data, dict) else {"result": data}


def _rpc_http(server: McpServerConfig, method: str, params: dict[str, object], *, local_only: bool, timeout: float) -> dict[str, Any]:
    pinned, host_hdr, sni_host = validate_server_target(server, local_only=local_only)
    headers, auth_used = _auth_headers(server, host_hdr)
    resolved_params, param_used = secret_broker.resolve_for_origin(params, server.url.strip())
    used = (*auth_used, *param_used)
    ext = {"sni_hostname": sni_host} if pinned.startswith("https://") and sni_host else {}
    with httpx.Client(timeout=timeout, follow_redirects=False, trust_env=False) as client:
        with client.stream("POST", pinned, headers=identity_headers(headers), json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": _INIT_PARAMS}, extensions=ext) as init_r:
            if init_r.status_code >= 400:
                raise RuntimeError(f"MCP HTTP initialize failed ({init_r.status_code})")
            if sid := init_r.headers.get("mcp-session-id"):
                headers["Mcp-Session-Id"] = sid
        call_r = request_capped(client, "POST", pinned, headers=headers, json={"jsonrpc": "2.0", "id": 2, "method": method, "params": resolved_params}, extensions=ext)
        if call_r.status_code >= 400:
            raise RuntimeError(f"MCP HTTP {method} failed ({call_r.status_code})")
        reply = _parse_http_json(call_r)
    if reply.get("error"):
        err_msg = str(reply["error"].get("message") if isinstance(reply["error"], dict) else reply["error"])
        raise RuntimeError(secret_broker.redact_resolved(err_msg, used)[:240])
    result = reply["result"] if isinstance(reply.get("result"), dict) else {"value": reply.get("result")}
    return json.loads(secret_broker.redact_resolved(json.dumps(result, default=str), used))


def list_server_tools(server: McpServerConfig, *, local_only: bool = False, timeout: float = 8.0) -> list[McpToolInfo]:
    validate_server_target(server, local_only=local_only)
    res = _rpc_stdio(server, "tools/list", {}, timeout) if server.transport == "stdio" else _rpc_http(server, "tools/list", {}, local_only=local_only, timeout=timeout)
    raw_tools = res.get("tools") if isinstance(res, dict) else None
    return [
        McpToolInfo(name=name[:120], description=str(item.get("description") or "")[:500], input_schema=item["inputSchema"] if isinstance(item.get("inputSchema"), dict) else {}, policy=server.tool_policies.get(name, server.default_policy))
        for item in (raw_tools if isinstance(raw_tools, list) else [])[:120]
        if isinstance(item, dict) and (name := str(item.get("name") or "").strip())
    ]


def call_server_tool(server: McpServerConfig, tool_name: str, arguments: dict[str, object], *, local_only: bool = False, timeout: float = 12.0) -> dict[str, Any]:
    validate_server_target(server, local_only=local_only)
    params: dict[str, object] = {"name": tool_name, "arguments": arguments}
    res = _rpc_stdio(server, "tools/call", params, timeout) if server.transport == "stdio" else _rpc_http(server, "tools/call", params, local_only=local_only, timeout=timeout)
    return json.loads(scrub_secrets(json.dumps(res, default=str)))
