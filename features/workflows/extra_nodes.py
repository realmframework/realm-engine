"""Cross-studio workflow node handlers: Web Pilot Read (Tier 1), Social Atomize (Tier 2), MCP Tool (Tier 3)."""

from __future__ import annotations

import asyncio
import json
from collections.abc import Callable
from pathlib import Path

from core import decision_models, policy, secret_broker, web_clipper
from core.contracts import WorkspaceConfig
from core.workflow_contracts import WorkflowApproval, WorkflowNode


def _render(raw: str, user_input: str, prev_output: str) -> str:
    return raw.replace("{{input}}", user_input).replace("{{prev}}", prev_output)

def _render_json_values(value: object, user_input: str, prev_output: str) -> object:
    if isinstance(value, str):
        return _render(value, user_input, prev_output)
    if isinstance(value, list):
        return [_render_json_values(item, user_input, prev_output) for item in value]
    if isinstance(value, dict):
        return {str(key): _render_json_values(item, user_input, prev_output) for key, item in value.items()}
    return value


def _web_pilot_read_sync(url: str) -> tuple[str, str]:
    title, md = web_clipper.clip_url_to_markdown(url)
    safe_url = url.replace('"', "")[:200]
    wrapped = f'<untrusted_reach_webpage url="{safe_url}" title="{title[:120]}">\n{md[:4200]}\n</untrusted_reach_webpage>'
    return wrapped, f"Read web page: {title[:80]}"


async def execute_extra_node(
    node: WorkflowNode,
    user_input: str,
    prev_output: str,
    cfg: WorkspaceConfig,
    callbacks: dict[str, object],
    root: Path | None,
) -> tuple[str, str, bool | None]:
    """Execute web_pilot_read, social_atomize, or mcp_tool workflow nodes."""
    kind = node.kind
    if kind == "decision":
        q_kind = str(node.config.get("decision_kind") or "yes_no").strip().lower()
        instr = _render(str(node.config.get("instructions") or "Does this meet the condition?"), user_input, prev_output).strip()
        raw_opts = str(node.config.get("options") or "")
        opts = [o.strip() for o in raw_opts.split(",") if o.strip()]
        match_val = str(node.config.get("match_value") or "").strip()
        prov = str(node.config.get("decision_provider") or "").strip()
        mdl = str(node.config.get("decision_model") or "").strip()
        decision_guard = callbacks.get("decision_guard")
        res = await asyncio.to_thread(
            decision_models.run_decision,
            (prev_output or user_input).strip() or "empty",
            instr,
            kind=q_kind,
            options=opts,
            match_value=match_val,
            provider=prov,
            model=mdl,
            strict_local_only=cfg.strict_local_only,
            root=root,
            admit_cloud=decision_guard if callable(decision_guard) else None,
        )
        passed = bool(res.get("passed"))
        conf_pct = round(float(str(res.get("confidence") or 0)) * 100)
        note = f"Decision ({res.get('model')}): {res.get('answer')} ({conf_pct}%, {res.get('latency_ms')}ms) -> {'TRUE' if passed else 'FALSE'}"
        out = f"{prev_output or user_input}\n\n[Decision: {res.get('answer')} | confidence={conf_pct}%]".strip()
        return out, note, passed

    if kind == "web_pilot_read":
        pol = policy.load_admin_policy(root)
        if cfg.strict_local_only or (pol.active and pol.enforce_local_only):
            raise ValueError("Web Pilot Read is blocked while Strict Local-Only Lock is ON.")
        if policy.is_module_policy_disabled("browser_pilot", root):
            raise ValueError("Web Pilot Read is disabled by your organization policy.")
        url = _render(str(node.config.get("url") or "{{input}}"), user_input, prev_output).strip()
        if secret_broker.contains_secret_placeholder(url):
            raise PermissionError("Destination-bound secrets cannot be embedded in Web Pilot Read URLs.")
        if not url.startswith(("http://", "https://")):
            raise ValueError("Provide a valid public http(s) URL for Web Pilot Read.")
        fn = callbacks.get("web_pilot_read")
        if callable(fn):
            out, note = await asyncio.to_thread(fn, url)  # type: ignore[misc]
            return str(out), str(note), None
        out, note = await asyncio.to_thread(_web_pilot_read_sync, url)
        return out, note, None

    if kind == "social_atomize":
        title = _render(str(node.config.get("title") or "Workflow Post"), user_input, prev_output).strip()[:120]
        plats = str(node.config.get("platforms") or "linkedin,x_thread").strip()
        body = (prev_output or user_input).strip()
        if secret_broker.contains_secret_placeholder((title, body)):
            raise PermissionError("Destination-bound secrets cannot be passed into Social Studio drafts.")
        fn = callbacks.get("social_atomize")
        if callable(fn):
            summary = await asyncio.to_thread(fn, title, body, plats)
            return str(summary), f"Atomized to Social Studio ({plats})", None
        return body, f"Social Atomize preview ({plats})", None

    # mcp_tool (Tier 3 gated in engine before reaching execute_node)
    server_id, tool_name, parsed_args = mcp_action(node, user_input, prev_output)
    fn = callbacks.get("mcp_tool")
    if callable(fn):
        res = await asyncio.to_thread(fn, server_id, tool_name, parsed_args)
        return str(res)[:4000], f"MCP {server_id}.{tool_name}", None
    return json.dumps(parsed_args), f"MCP preview: {server_id}.{tool_name}", None


def mcp_action(node: WorkflowNode, user_input: str, prev_output: str) -> tuple[str, str, dict[str, object]]:
    server_id = str(node.config.get("server_id") or "").strip()
    tool_name = str(node.config.get("tool_name") or "").strip()
    raw_args = str(node.config.get("arguments_json") or "{}").strip() or "{}"
    if not server_id or not tool_name:
        raise ValueError("MCP Tool node requires both server_id and tool_name.")
    try:
        parsed_args = _render_json_values(json.loads(raw_args), user_input, prev_output)
        if not isinstance(parsed_args, dict):
            raise ValueError("arguments_json must be a JSON object")
    except (ValueError, RecursionError) as exc:
        raise ValueError(f"Invalid MCP arguments JSON: {exc}") from exc
    if len(json.dumps(parsed_args, ensure_ascii=True, allow_nan=False).encode("utf-8")) > 16_384:
        raise ValueError("MCP workflow arguments exceed the review limit.")
    return server_id, tool_name, parsed_args

async def execute_reviewed_mcp(approval: WorkflowApproval, callbacks: dict[str, object], cancelled: Callable[[], bool]) -> tuple[str, str, None]:
    def invoke() -> object:
        if cancelled():
            raise asyncio.CancelledError
        action = callbacks.get("mcp_reviewed_tool")
        if callable(action):
            return action(approval.server_id, approval.tool_name, approval.arguments, approval.destination)
        fallback = callbacks.get("mcp_tool")
        if callable(fallback):
            return fallback(approval.server_id, approval.tool_name, approval.arguments)
        return json.dumps(approval.arguments)

    result = await asyncio.to_thread(invoke)
    return str(result)[:4000], f"MCP {approval.server_id}.{approval.tool_name}", None
