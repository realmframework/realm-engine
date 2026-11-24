"""Tool dispatch & post-tool hook execution helper for REALM Agentic Harness."""

from __future__ import annotations

import asyncio
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from core import contracts, harness_context, harness_hooks
from core import harness_contracts as hc
from features.agent_harness import subagents, tools_exec, tools_fs

CallToolsFn = subagents.CallToolsFn
ALL_TOOLS: list[dict[str, Any]] = [*tools_fs.FS_TOOL_SCHEMAS, *tools_exec.EXEC_TOOL_SCHEMAS]
TOOL_TIERS = tools_exec.TOOL_TIERS
detect_verify_presets = tools_exec.detect_verify_presets
tool_run_verification = tools_exec.tool_run_verification


def dispatch_sync_tool(
    name: str,
    args: dict[str, object],
    cwd: Path,
    snaps: dict[str, hc.CheckpointFileSnap],
    cbs: dict[str, Callable[..., object]],
) -> tuple[bool, str, str]:
    """Execute one synchronous filesystem, Git, verify, command, or callback tool."""
    if name == "list_files":
        return tools_fs.tool_list_files(cwd, str(args.get("path") or ""), int(str(args.get("max_depth") or 3)))
    if name == "read_file":
        return tools_fs.tool_read_file(cwd, str(args.get("path") or ""), int(str(args.get("start_line") or 1)), int(str(args.get("end_line") or 180)))
    if name == "grep_search":
        return tools_fs.tool_grep_search(cwd, str(args.get("pattern") or ""), str(args.get("path") or ""), str(args.get("glob") or "*"))
    if name == "edit_file":
        return tools_fs.tool_edit_file(cwd, str(args.get("path") or ""), str(args.get("target") or ""), str(args.get("replacement") or ""), snaps)
    if name == "write_file":
        return tools_fs.tool_write_file(cwd, str(args.get("path") or ""), str(args.get("content") or ""), snaps)
    if name == "git_status":
        return tools_exec.tool_git_status(cwd)
    if name == "git_diff":
        return tools_exec.tool_git_diff(cwd, str(args.get("path") or ""))
    if name == "git_commit":
        return tools_exec.tool_git_commit(cwd, str(args.get("message") or ""))
    if name == "run_verification":
        return tools_exec.tool_run_verification(cwd, str(args.get("preset_id") or ""))
    if name == "run_command":
        return tools_exec.tool_run_command(cwd, str(args.get("command") or ""))
    return tools_exec.run_callback_tool(name, args, cbs)


async def execute_checked_tool(
    *,
    run_id: str,
    step: int,
    cid: str,
    cname: str,
    cargs: dict[str, object],
    root: Path,
    area: str,
    active_cwd: Path,
    cfg: contracts.WorkspaceConfig,
    tutor_cfg: contracts.TutorConfig,
    call_tools: subagents.CallToolsFn,
    snaps: dict[str, hc.CheckpointFileSnap],
    callbacks: dict[str, Callable[..., object]],
    hook_rules: list[hc.HarnessHookRule],
    api_key_lookup: Callable[[str], str | None] | None,
) -> tuple[hc.ToolResult, str, bool]:
    """Run one approved tool call, fire PostTool hooks, truncate+spool output, return (ToolResult, edited_path, verified_now)."""
    tier = tools_exec.TOOL_TIERS.get(cname, "tier_3")
    t0 = time.monotonic()
    if cname == "spawn_subagent":
        sub_out = await subagents.run_isolated_subagent(
            root=root, area=area, workspace_dir=active_cwd, role=str(cargs.get("role") or "research"),
            prompt=str(cargs.get("prompt") or ""), agent_id=str(cargs.get("agent_id") or ""),
            cfg=cfg, primary_cfg=tutor_cfg, call_tools=call_tools, callbacks=callbacks, api_key_lookup=api_key_lookup,
        )
        ok, out, diff = True, sub_out, ""
    else:
        ok, out, diff = await asyncio.to_thread(dispatch_sync_tool, cname, cargs, active_cwd, snaps, callbacks)
    edited_path = ""
    if ok and cname in {"edit_file", "write_file"} and (p := str(cargs.get("path") or "")):
        edited_path = p
        for pid in harness_hooks.matching_post_tool_presets(hook_rules, cname, cargs):
            _, pout, _ = await asyncio.to_thread(tools_exec.tool_run_verification, active_cwd, pid)
            out += f"\n[PostTool Hook {pid}]\n{pout[:1000]}"
    trunc = harness_context.truncate_tool_output(out, run_id, step, root=root)
    tr = hc.ToolResult(
        call_id=cid, name=cname, tier=tier, ok=ok, output=str(trunc["text"]),
        diff=diff[:6000], spool_path=str(trunc["spool_path"]), duration_ms=int((time.monotonic() - t0) * 1000),
    )
    return tr, edited_path, (cname == "run_verification" and ok)
