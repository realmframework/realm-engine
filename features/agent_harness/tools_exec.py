"""Execution, Git, verification, and cross-studio callback tools for REALM Agentic Harness."""

from __future__ import annotations

import os
import shlex
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any

from core import sandbox_driver
from core.autonomy import ActionTier
from core.subprocess_utils import run_utf8, safe_git_argv, sanitized_subprocess_env

EXEC_TOOL_SCHEMAS: list[dict[str, Any]] = [
    {"type": "function", "function": {"name": "vault_search", "description": "Search indexed workspace knowledge passages using Hybrid RAG.", "parameters": {"type": "object", "properties": {"query": {"type": "string"}, "top_k": {"type": "integer", "default": 5}}, "required": ["query"]}}},
    {"type": "function", "function": {"name": "git_status", "description": "Show current Git branch and modified/untracked files.", "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {"name": "git_diff", "description": "Show unstaged/staged Git diff (optionally for one file path).", "parameters": {"type": "object", "properties": {"path": {"type": "string", "default": ""}}}}},
    {"type": "function", "function": {"name": "run_verification", "description": "Request approval to run a project lint, typecheck, or test preset.", "parameters": {"type": "object", "properties": {"preset_id": {"type": "string", "default": ""}}}}},
    {"type": "function", "function": {"name": "update_plan", "description": "Update the live step-by-step plan checklist shown to the user.", "parameters": {"type": "object", "properties": {"steps": {"type": "array", "items": {"type": "object", "properties": {"title": {"type": "string"}, "status": {"type": "string", "enum": ["pending", "in_progress", "done", "skipped", "failed"]}}, "required": ["title", "status"]}}}, "required": ["steps"]}}},
    {"type": "function", "function": {"name": "spawn_subagent", "description": "Delegate a focused read-only research or verification task to a context-isolated specialist subagent.", "parameters": {"type": "object", "properties": {"role": {"type": "string", "enum": ["research", "verify"], "default": "research"}, "prompt": {"type": "string"}, "agent_id": {"type": "string", "default": ""}}, "required": ["prompt"]}}},
    {"type": "function", "function": {"name": "run_command", "description": "Run a bounded shell command inside the workspace (Tier 3 — requires Player approval).", "parameters": {"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]}}},
    {"type": "function", "function": {"name": "git_commit", "description": "Stage and create a local Git commit (Tier 3 — requires Player approval).", "parameters": {"type": "object", "properties": {"message": {"type": "string"}}, "required": ["message"]}}},
    {"type": "function", "function": {"name": "mcp_tool", "description": "Invoke a configured MCP Client Hub tool (Tier 3 — requires Player approval).", "parameters": {"type": "object", "properties": {"server_id": {"type": "string"}, "tool_name": {"type": "string"}, "arguments": {"type": "object"}}, "required": ["server_id", "tool_name"]}}},
]

TOOL_TIERS: dict[str, ActionTier] = {
    "list_files": "tier_1",
    "read_file": "tier_1",
    "grep_search": "tier_1",
    "vault_search": "tier_1",
    "git_status": "tier_1",
    "git_diff": "tier_1",
    "update_plan": "tier_1",
    "spawn_subagent": "tier_1",
    "edit_file": "tier_2",
    "write_file": "tier_2",
    "run_verification": "tier_3",
    "run_command": "tier_3",
    "git_commit": "tier_3",
    "mcp_tool": "tier_3",
}

_PRESET_SPECS: tuple[tuple[str, str, list[str], tuple[str, ...]], ...] = (
    ("ruff", "Ruff Lint", ["uv", "run", "ruff", "check", "."], ("pyproject.toml", "ruff.toml")),
    ("pyright", "Pyright Typecheck", ["uv", "run", "pyright"], ("pyproject.toml", "pyrightconfig.json")),
    ("pytest", "Pytest Suite", ["uv", "run", "pytest", "-q"], ("pyproject.toml", "pytest.ini", "tests")),
    ("npm_test", "npm test", ["npm", "test", "--", "--watchAll=false"], ("package.json",)),
    ("cargo_test", "cargo test", ["cargo", "test"], ("Cargo.toml",)),
    ("go_test", "go test", ["go", "test", "./..."], ("go.mod",)),
)


def detect_verify_presets(cwd: Path) -> list[dict[str, object]]:
    """List project verification presets without starting a process."""
    if not cwd.is_dir():
        return []
    found: list[dict[str, object]] = []
    for pid, label, cmd, markers in _PRESET_SPECS:
        if any((cwd / m).exists() for m in markers):
            found.append({"id": pid, "label": label, "command": " ".join(cmd), "argv": cmd})
    return found


def _run_argv(argv: list[str], cwd: Path, timeout: float = 45.0) -> tuple[bool, str]:
    try:
        proc = run_utf8(argv, cwd=cwd, timeout=timeout, env=sanitized_subprocess_env(), check=False)
    except FileNotFoundError:
        return False, f"Command not found: {argv[0]}"
    except subprocess.TimeoutExpired:
        return False, f"Command timed out after {int(timeout)}s."
    except OSError as exc:
        return False, f"Could not run command: {exc}"
    out = "\n".join(p for p in (proc.stdout.strip(), proc.stderr.strip()) if p) or "(no output)"
    return proc.returncode == 0, f"Exit code {proc.returncode}\n{out}"


def tool_git_status(cwd: Path) -> tuple[bool, str, str]:
    ok, out = _run_argv(safe_git_argv(["status", "--short", "--branch"]), cwd, timeout=10.0)
    return ok, out, ""


def tool_git_diff(cwd: Path, path: str = "") -> tuple[bool, str, str]:
    args = ["diff", "--no-ext-diff", "--no-color"]
    if path.strip() and ".." not in Path(path).parts and not path.startswith("-"):
        args.extend(["--", path.strip()])
    ok, out = _run_argv(safe_git_argv(args), cwd, timeout=12.0)
    return ok, out, out if ok else ""


def tool_git_commit(cwd: Path, message: str) -> tuple[bool, str, str]:
    msg = (message or "").strip()[:200]
    if not msg:
        return False, "Commit message is required.", ""
    ok_a, out_a = _run_argv(safe_git_argv(["add", "-A"]), cwd, timeout=15.0)
    if not ok_a:
        return False, out_a, ""
    ok_c, out_c = _run_argv(safe_git_argv(["commit", "-m", msg]), cwd, timeout=20.0)
    return ok_c, out_c, ""


def verification_preset(cwd: Path, preset_id: str = "") -> dict[str, object] | None:
    presets = detect_verify_presets(cwd)
    return next((p for p in presets if p["id"] == preset_id), None) if preset_id else next(iter(presets), None)


def tool_run_verification(cwd: Path, preset_id: str, *, approved: bool = False, sandbox_mode: sandbox_driver.SandboxMode = "off") -> tuple[bool, str, str]:
    if not approved:
        return False, "Project verification requires explicit approval.", ""
    chosen = verification_preset(cwd, preset_id) if preset_id else None
    if chosen is None:
        return False, "The approved verification preset is unavailable.", ""
    argv = chosen["argv"] if isinstance(chosen["argv"], list) else []
    ok, out = sandbox_driver.run_in_sandbox(sandbox_mode, cwd, argv, timeout=60.0) if sandbox_mode != "off" else _run_argv(argv, cwd, timeout=60.0)
    return ok, f"[{chosen['label']}] {out}", ""


def _split_command_argv(raw: str, *, is_windows: bool | None = None) -> list[str]:
    win = (os.name == "nt") if is_windows is None else is_windows
    parts = shlex.split(raw, posix=not win)
    return [tok[1:-1] if len(tok) >= 2 and tok[0] == tok[-1] and tok[0] in ('"', "'") else tok for tok in parts] if win else parts


def tool_run_command(cwd: Path, command: str, *, sandbox_mode: sandbox_driver.SandboxMode = "off") -> tuple[bool, str, str]:
    raw = (command or "").strip()
    if not raw or len(raw) > 400:
        return False, "Provide a concise workspace command (1–400 chars).", ""
    try:
        argv = _split_command_argv(raw)
    except ValueError as exc:
        return False, f"Invalid command syntax: {exc}", ""
    if not argv or any(tok in {"|", ";", "&&", "||", "`", "$(", ">", ">>"} for tok in argv):
        return False, "Shell pipes/chaining are disabled for safety; run one command at a time.", ""
    ok, out = sandbox_driver.run_in_sandbox(sandbox_mode, cwd, argv, timeout=45.0) if sandbox_mode != "off" else _run_argv(argv, cwd, timeout=45.0)
    return ok, out, ""


def run_callback_tool(name: str, args: dict[str, object], callbacks: dict[str, Callable[..., object]]) -> tuple[bool, str, str]:
    fn = callbacks.get(name)
    if fn is None:
        return False, f"Tool '{name}' is not enabled in this workspace.", ""
    try:
        res = fn(**args)
        return True, str(res), ""
    except Exception as exc:
        return False, f"{name} failed: {exc}", ""
