"""Deterministic Lifecycle Hooks (PreToolUse / PostToolUse / OnStop) for REALM Agentic Harness."""

from __future__ import annotations

import fnmatch
import os
import re
from contextlib import suppress
from pathlib import Path

from core import harness_contracts as hc
from core import json_store as js

_HOOKS_FILE = "hooks.json"

DEFAULT_HOOKS: tuple[hc.HarnessHookRule, ...] = (
    hc.HarnessHookRule(
        id="hk_deny_secrets",
        label="Block secret & credential file access (.env*, *.key, secrets.*)",
        event="pre_tool",
        tool_pattern="read_file|edit_file|write_file",
        path_pattern="*.env*|*.key|*.pem|*secrets.json|*policy.json",
        action="deny",
        enabled=True,
        builtin=True,
    ),
    hc.HarnessHookRule(
        id="hk_deny_destructive_cmd",
        label="Block destructive shell commands (rm -rf, git push --force, curl|sh)",
        event="pre_tool",
        tool_pattern="run_command",
        command_pattern=r"(rm\s+-rf\s+/|rm\s+-rf\s+~|git\s+push\s+.*--force|curl\s+.*\|\s*(sh|bash)|mkfs\.|dd\s+if=)",
        action="deny",
        enabled=True,
        builtin=True,
    ),
    hc.HarnessHookRule(
        id="hk_post_edit_lint",
        label="Auto-run fast lint after code edits",
        event="post_tool",
        tool_pattern="edit_file|write_file",
        path_pattern="*.py|*.ts|*.tsx|*.js|*.jsx",
        action="verify_preset",
        preset_id="ruff",
        enabled=False,
        builtin=True,
    ),
    hc.HarnessHookRule(
        id="hk_on_stop_verify",
        label="Require passing verification before completing after code edits",
        event="on_stop",
        tool_pattern="*",
        action="require_verify",
        enabled=True,
        builtin=True,
    ),
)


def hooks_store_path(root: Path) -> Path:
    base = root.resolve()
    p = (base / _HOOKS_FILE).resolve()
    if not p.is_relative_to(base) or p.is_symlink():
        raise ValueError("Hooks file cannot be a symbolic link or escape data root.")
    return p


def load_hooks(root: Path) -> hc.HarnessHooksState:
    path = hooks_store_path(root)
    if not path.is_file():
        return hc.HarnessHooksState(rules=list(DEFAULT_HOOKS))
    with js.store_lock(path):
        st = js.load_model_json(path, hc.HarnessHooksState, lambda: hc.HarnessHooksState(rules=list(DEFAULT_HOOKS)))
    if not st.rules:
        return hc.HarnessHooksState(rules=list(DEFAULT_HOOKS))
    return st


def save_hooks(root: Path, state: hc.HarnessHooksState) -> hc.HarnessHooksState:
    path = hooks_store_path(root)
    with js.store_lock(path):
        saved = js.save_model_json(state, path, hc.HarnessHooksState)
    if os.name != "nt":
        with suppress(OSError):
            os.chmod(path, 0o600)
    return saved


def _matches_pipe_glob(value: str, pattern: str) -> bool:
    clean_pat = (pattern or "").strip()
    if not clean_pat or clean_pat == "*":
        return True
    low = (value or "").lower()
    return any(fnmatch.fnmatch(low, seg.strip().lower()) for seg in clean_pat.split("|") if seg.strip())


def evaluate_pre_tool(rules: list[hc.HarnessHookRule], tool_name: str, args: dict[str, object]) -> dict[str, object] | None:
    """Return {'action':'deny'|'warn', 'rule_id', 'reason'} if any enabled pre_tool hook matches."""
    target_path = str(args.get("path") or "")
    target_cmd = str(args.get("command") or "")
    for rule in rules:
        if not rule.enabled or rule.event != "pre_tool":
            continue
        if not _matches_pipe_glob(tool_name, rule.tool_pattern):
            continue
        if rule.path_pattern and (not target_path or not _matches_pipe_glob(target_path, rule.path_pattern)):
            continue
        if rule.command_pattern:
            try:
                if not target_cmd or not re.search(rule.command_pattern, target_cmd, re.IGNORECASE):
                    continue
            except re.error:
                continue
        if rule.action in {"deny", "warn"}:
            return {"action": rule.action, "rule_id": rule.id, "reason": f"Hook blocked/flagged: {rule.label}"}
    return None


def matching_post_tool_presets(rules: list[hc.HarnessHookRule], tool_name: str, args: dict[str, object]) -> list[str]:
    """Return verification preset IDs requested by enabled post_tool hooks."""
    target_path = str(args.get("path") or "")
    presets: list[str] = []
    for rule in rules:
        if not rule.enabled or rule.event != "post_tool" or rule.action != "verify_preset":
            continue
        if not _matches_pipe_glob(tool_name, rule.tool_pattern):
            continue
        if rule.path_pattern and (not target_path or not _matches_pipe_glob(target_path, rule.path_pattern)):
            continue
        if rule.preset_id and rule.preset_id not in presets:
            presets.append(rule.preset_id)
    return presets


def requires_stop_verification(rules: list[hc.HarnessHookRule], edited_files: list[str], verified_ok: bool) -> str:
    """Return a concise enforcement note if an enabled on_stop hook requires verification before stopping."""
    if not edited_files or verified_ok:
        return ""
    for rule in rules:
        if rule.enabled and rule.event == "on_stop" and rule.action == "require_verify":
            return f"OnStop hook ({rule.label}): code files were edited without a passing verification run."
    return ""
