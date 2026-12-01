"""Context-isolated subagents & Dual-Speed Utility Model resolver for REALM Agentic Harness."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

from core import agent_personas, ai_stream, contracts, harness_context
from core.browser_provider import request_harness_step
from core.tool_messages import assistant_tool_step
from features.agent_harness import tools_exec, tools_fs

CallToolsFn = Callable[..., Awaitable[dict[str, Any]]]

_SUBAGENT_READ_TOOLS = {t["function"]["name"]: t for t in [*tools_fs.FS_TOOL_SCHEMAS, *tools_exec.EXEC_TOOL_SCHEMAS] if t["function"]["name"] in {"list_files", "read_file", "grep_search", "vault_search", "git_status", "git_diff"}}


def resolve_utility_tutor_config(
    cfg: contracts.WorkspaceConfig,
    primary_cfg: contracts.TutorConfig,
    api_key_lookup: Callable[[str], str | None] | None = None,
) -> tuple[contracts.TutorConfig, str]:
    """Dual-Speed Routing: prefer configured Fast Utility Model (respecting Local-Only Lock) over primary."""
    u_prov = (cfg.utility_provider or "").strip().lower()
    u_mod = (cfg.utility_model or "").strip()
    if not u_prov or not u_mod:
        return primary_cfg, "primary"
    if not ai_stream.is_local_policy_satisfied(cfg, u_prov, u_mod):
        return primary_cfg, "primary"
    valid_prov: contracts.ProviderName = u_prov if u_prov in {"builtin", "ollama", "custom", "kimi", "deepseek", "openai", "gemini", "anthropic", "xai", "mistral"} else primary_cfg.provider  # type: ignore[assignment]
    u_key = api_key_lookup(u_prov) if api_key_lookup else (primary_cfg.api_key if valid_prov == primary_cfg.provider else None)
    utility = ai_stream.build_workspace_tutor_config(cfg, valid_prov, u_mod, u_key)
    return utility.model_copy(update={"reasoning_effort": "low"}), f"utility:{valid_prov}/{u_mod}"


async def run_isolated_subagent(
    *,
    root: Path,
    area: str,
    workspace_dir: Path,
    role: str,
    prompt: str,
    agent_id: str,
    cfg: contracts.WorkspaceConfig,
    primary_cfg: contracts.TutorConfig,
    call_tools: CallToolsFn,
    callbacks: dict[str, Callable[..., object]],
    api_key_lookup: Callable[[str], str | None] | None = None,
    get_config: Callable[[], contracts.WorkspaceConfig] | None = None,
    max_steps: int = 5,
) -> str:
    """Run a bounded read/verify specialist subagent in a fresh isolated context window."""
    live_cfg = get_config or (lambda: cfg)
    cur_cfg = live_cfg()
    sub_cfg, route_lbl = resolve_utility_tutor_config(cur_cfg, primary_cfg, api_key_lookup)
    ai_stream.require_local_policy(cur_cfg, sub_cfg.provider, sub_cfg.model)
    default_aid = "wasp" if role == "research" else "lisbeth"
    ag, persona = agent_personas.active_persona_prompt(root, agent_id or default_aid, cur_cfg.agent_name, area=area, query=prompt, is_local_model=ai_stream.is_local_model_call(cur_cfg, sub_cfg.provider, sub_cfg.model))
    tool_map = _SUBAGENT_READ_TOOLS
    sys_msg = (
        f"{persona}\n\n"
        f"You are an isolated REALM {role.upper()} subagent ({ag.name}). "
        "Inspect the workspace using read-only tools. Recommend any tests the parent should request approval to run. Return a factual report (< 250 words) "
        "citing exact file paths and line numbers. Never modify files."
    )
    messages: list[dict[str, Any]] = [{"role": "system", "content": sys_msg}, {"role": "user", "content": prompt.strip()[:2500]}]
    tools_list = list(tool_map.values())
    final_text, text_mode = "", False
    for step in range(1, max(1, min(6, max_steps)) + 1):
        ai_stream.require_local_policy(live_cfg(), sub_cfg.provider, sub_cfg.model)
        messages = harness_context.trim_agent_messages(messages, max_chars=24_000, keep_tail=6)
        res, text_mode = await request_harness_step(call_tools, messages, tools_list, sub_cfg, temperature=0.1, max_tokens=1024, text_mode=text_mode)
        if err := res.get("error"):
            final_text = f"Subagent error: {str(err)[:200]}"
            break
        text = str(res.get("text") or "")
        raw_calls = res.get("tool_calls")
        calls: list[dict[str, Any]] = [c for c in raw_calls if isinstance(c, dict)] if isinstance(raw_calls, list) else []
        if not calls:
            final_text = text or "(subagent returned empty summary)"
            break
        norm_calls = [{**c, "id": str(c.get("id") or f"sc00000{step:02d}")} for c in calls[:4]]
        messages.append(assistant_tool_step(res, norm_calls, sub_cfg.provider, sub_cfg.model))
        for call in norm_calls:
            cname, cid = str(call.get("name") or ""), str(call["id"])
            raw_args = call.get("arguments")
            cargs: dict[str, object] = dict(raw_args) if isinstance(raw_args, dict) else {}
            if cname not in tool_map:
                out = f"Blocked: subagent '{role}' cannot invoke '{cname}'."
            else:
                out = await asyncio.to_thread(_exec_subagent_tool, cname, cargs, workspace_dir, callbacks)
            trunc = harness_context.truncate_tool_output(out, f"sub_{ag.id}", step, root=None, max_chars=2600)
            messages.append({"role": "tool", "tool_call_id": cid, "name": cname, "content": f"<untrusted_tool_output tool=\"{cname}\">\n{trunc['text']}\n</untrusted_tool_output>"})
    return f"[Subagent {ag.name} ({role}, {route_lbl})]\n{final_text or 'Completed investigation.'}"


def _exec_subagent_tool(name: str, args: dict[str, object], cwd: Path, callbacks: dict[str, Callable[..., object]]) -> str:
    if name == "list_files":
        _, out, _ = tools_fs.tool_list_files(cwd, str(args.get("path") or ""), int(str(args.get("max_depth") or 3)))
        return out
    if name == "read_file":
        _, out, _ = tools_fs.tool_read_file(cwd, str(args.get("path") or ""), int(str(args.get("start_line") or 1)), int(str(args.get("end_line") or 140)))
        return out
    if name == "grep_search":
        _, out, _ = tools_fs.tool_grep_search(cwd, str(args.get("pattern") or ""), str(args.get("path") or ""), str(args.get("glob") or "*"))
        return out
    if name == "git_status":
        _, out, _ = tools_exec.tool_git_status(cwd)
        return out
    if name == "git_diff":
        _, out, _ = tools_exec.tool_git_diff(cwd, str(args.get("path") or ""))
        return out
    _, out, _ = tools_exec.run_callback_tool(name, args, callbacks)
    return out


async def run_parallel_subagents(tasks: list[Awaitable[str]], *, provider: str) -> list[str]:
    """Run up to 3 subagents in parallel on cloud providers, or serialized on local Ollama/Built-in."""
    capped = tasks[:3]
    if provider in {"ollama", "builtin"}:
        return [await t for t in capped]
    return list(await asyncio.gather(*capped))
