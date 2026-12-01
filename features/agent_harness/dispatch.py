"""Tool dispatch & post-tool hook execution helper for REALM Agentic Harness."""

from __future__ import annotations

import asyncio
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from core import (
    ai_stream,
    contracts,
    harness_context,
    harness_hooks,
    idempotency,
    sandbox_driver,
    skills_store,
    spec_verifier,
)
from core import harness_contracts as hc
from features.agent_harness import checkpoints, subagents, tools_exec, tools_fs

CallToolsFn = subagents.CallToolsFn
TOOL_TIERS = tools_exec.TOOL_TIERS
ALL_TOOLS: list[dict[str, Any]] = [*tools_fs.FS_TOOL_SCHEMAS, *tools_exec.EXEC_TOOL_SCHEMAS]
detect_verify_presets, verification_preset = tools_exec.detect_verify_presets, tools_exec.verification_preset

def scoped_tools(root: Path, query: str, realm_class: str) -> dict[str, dict[str, Any]]:
    available = {tool["function"]["name"]: tool for tool in ALL_TOOLS}
    _, active = skills_store.match_skills(root, query=query, realm_class=realm_class)
    for skill in active:
        names = set(skill.allowed_tools) or {name for name in available if TOOL_TIERS.get(name) == "tier_1" and name != "spawn_subagent"}
        available = {name: tool for name, tool in available.items() if name in names}
    return available

def is_local_model(cfg: contracts.WorkspaceConfig, tutor_cfg: contracts.TutorConfig) -> bool:
    return ai_stream.is_local_model_call(cfg, tutor_cfg.provider, tutor_cfg.model)


async def await_approval(pending: dict[str, tuple[asyncio.Event, dict[str, bool]]], run_id: str, ev: asyncio.Event, holder: dict[str, bool]) -> bool:
    try:
        await asyncio.wait_for(ev.wait(), timeout=180.0)
    except TimeoutError:
        return False
    finally:
        pending.pop(run_id, None)
    return holder["approved"]


def dispatch_sync_tool(
    name: str, args: dict[str, object], cwd: Path, snaps: dict[str, hc.CheckpointFileSnap],
    cbs: dict[str, Callable[..., object]], *, approved: bool = False,
    expected_target: dict[str, object] | None = None, sandbox_mode: sandbox_driver.SandboxMode = "off",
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
        return tools_exec.tool_run_verification(cwd, str(args.get("preset_id") or ""), approved=approved, sandbox_mode=sandbox_mode)
    if name == "run_command":
        return tools_exec.tool_run_command(cwd, str(args.get("command") or ""), sandbox_mode=sandbox_mode)
    if name == "mcp_tool" and expected_target is not None:
        return tools_exec.run_callback_tool(name, {**args, "expected_target": expected_target}, cbs)
    return tools_exec.run_callback_tool(name, args, cbs)


async def execute_checked_tool(
    *, run_id: str, step: int, cid: str, cname: str, cargs: dict[str, object], root: Path, area: str,
    active_cwd: Path, cfg: contracts.WorkspaceConfig, tutor_cfg: contracts.TutorConfig,
    call_tools: subagents.CallToolsFn, snaps: dict[str, hc.CheckpointFileSnap],
    callbacks: dict[str, Callable[..., object]], hook_rules: list[hc.HarnessHookRule],
    approved: bool = False, expected_target: dict[str, object] | None = None,
    get_config: Callable[[], contracts.WorkspaceConfig] | None = None,
    api_key_lookup: Callable[[str], str | None] | None,
    wt_active: bool = False, run_summary: str = "", sandbox_mode: sandbox_driver.SandboxMode = "off",
) -> tuple[hc.ToolResult, str, bool]:
    """Run one approved tool call with pre-tool checkpointing, idempotency, PostTool hooks & spooling."""
    tier, t0 = tools_exec.TOOL_TIERS.get(cname, "tier_3"), time.monotonic()
    if cname in {"edit_file", "write_file"} and not wt_active and (rel_p := str(cargs.get("path") or "").strip()):
        await asyncio.to_thread(checkpoints.persist_pre_tool_checkpoint, root, area, run_id, run_summary, active_cwd, rel_p, snaps)
    if cname == "spawn_subagent":
        sub_out = await subagents.run_isolated_subagent(
            root=root, area=area, workspace_dir=active_cwd, role=str(cargs.get("role") or "research"),
            prompt=str(cargs.get("prompt") or ""), agent_id=str(cargs.get("agent_id") or ""),
            cfg=cfg, primary_cfg=tutor_cfg, call_tools=call_tools, callbacks=callbacks, api_key_lookup=api_key_lookup, get_config=get_config,
        )
        ok, out, diff = True, sub_out, ""
    elif cname == "mcp_tool":
        ikey = idempotency.make_idempotency_key("harness_mcp", run_id, cid, cargs)
        claimed, cached = await asyncio.to_thread(idempotency.claim_or_replay, "harness_mcp", ikey, root=root)
        if not claimed:
            ok = not bool((cached or {}).get("duplicate_in_progress"))
            out, diff = str((cached or {}).get("output") or "Duplicate MCP tool call already in progress; skipped."), ""
        else:
            ok, out, diff = await asyncio.to_thread(dispatch_sync_tool, cname, cargs, active_cwd, snaps, callbacks, approved=approved, expected_target=expected_target, sandbox_mode=sandbox_mode)
            await asyncio.to_thread(idempotency.complete_key, "harness_mcp", ikey, {"output": out, "ok": ok}, root=root)
    else:
        ok, out, diff = await asyncio.to_thread(dispatch_sync_tool, cname, cargs, active_cwd, snaps, callbacks, approved=approved, expected_target=expected_target, sandbox_mode=sandbox_mode)
    edited_path = ""
    if ok and cname in {"edit_file", "write_file"} and (p := str(cargs.get("path") or "")):
        edited_path = p
        if presets := harness_hooks.matching_post_tool_presets(hook_rules, cname, cargs):
            out += f"\nA hook requested verification ({', '.join(presets)}). Use run_verification to request approval."
    trunc = harness_context.truncate_tool_output(out, run_id, step, root=root)
    tr = hc.ToolResult(
        call_id=cid, name=cname, tier=tier, ok=ok, output=str(trunc["text"]),
        diff=diff[:6000], spool_path=str(trunc["spool_path"]), duration_ms=int((time.monotonic() - t0) * 1000),
    )
    return tr, edited_path, (cname == "run_verification" and ok)


async def run_independent_spec_check(
    *, req: hc.HarnessRunRequest, root: Path, area: str, active_cwd: Path, edited_files: list[str],
    cfg: contracts.WorkspaceConfig, tutor_cfg: contracts.TutorConfig, call_tools: subagents.CallToolsFn,
    callbacks: dict[str, Callable[..., object]], api_key_lookup: Callable[[str], str | None] | None,
    get_config: Callable[[], contracts.WorkspaceConfig] | None,
) -> dict[str, object] | None:
    """Run deterministic REQ/Gherkin coverage check plus optional isolated read-only verify subagent."""
    if not (req.verify_specs or req.spec_req_ids):
        return None
    state = await asyncio.to_thread(spec_verifier.load_area_requirements, root, area)
    items = spec_verifier.select_target_requirements(state, req.spec_req_ids)
    report = await asyncio.to_thread(spec_verifier.evaluate_spec_coverage, items, active_cwd, edited_files)
    if req.verify_specs and items:
        _, diff_out, _ = await asyncio.to_thread(tools_exec.tool_git_diff, active_cwd, "")
        prompt = spec_verifier.build_independent_verifier_prompt(items, edited_files, diff_out)
        review = await subagents.run_isolated_subagent(
            root=root, area=area, workspace_dir=active_cwd, role="verify", prompt=prompt, agent_id="",
            cfg=cfg, primary_cfg=tutor_cfg, call_tools=call_tools, callbacks=callbacks,
            api_key_lookup=api_key_lookup, get_config=get_config, max_steps=4,
        )
        report["independent_review"] = review
    return report
