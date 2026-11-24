"""Safe canonical workspace filesystem tools (read_file, grep_search, list_files, edit_file, write_file)."""

from __future__ import annotations

import difflib
import fnmatch
import os
import re
from pathlib import Path
from typing import Any

from core import file_types
from core import harness_contracts as hc
from core.db import atomic_write_bytes, atomic_write_text
from features.agent_harness import checkpoints

MAX_READ_LINES, MAX_WRITE_BYTES = 260, 512 * 1024

def _is_link(p: Path) -> bool:
    return p.is_symlink() or (hasattr(os.path, "isjunction") and os.path.isjunction(p))

FS_TOOL_SCHEMAS: list[dict[str, Any]] = [
    {"type": "function", "function": {"name": "list_files", "description": "List files and folders inside the active workspace.", "parameters": {"type": "object", "properties": {"path": {"type": "string", "default": ""}, "max_depth": {"type": "integer", "default": 3}}}}},
    {"type": "function", "function": {"name": "read_file", "description": "Read numbered lines from a workspace file (use start_line/end_line for large files).", "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "start_line": {"type": "integer", "default": 1}, "end_line": {"type": "integer", "default": 180}}, "required": ["path"]}}},
    {"type": "function", "function": {"name": "grep_search", "description": "Search text/regex across workspace files (ignores .git, node_modules, secrets).", "parameters": {"type": "object", "properties": {"pattern": {"type": "string"}, "path": {"type": "string", "default": ""}, "glob": {"type": "string", "default": "*"}}, "required": ["pattern"]}}},
    {"type": "function", "function": {"name": "edit_file", "description": "Surgically replace an exact target string in an existing workspace file and return a unified diff.", "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "target": {"type": "string"}, "replacement": {"type": "string"}}, "required": ["path", "target", "replacement"]}}},
    {"type": "function", "function": {"name": "write_file", "description": "Create or overwrite a text/code file inside the active workspace.", "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "content": {"type": "string"}}, "required": ["path", "content"]}}},
]


def _safe_rel_target(workspace_dir: Path, raw_path: str, *, allow_root: bool = False) -> tuple[Path, Path]:
    base = workspace_dir.resolve()
    clean = (raw_path or "").strip().lstrip("/")
    if not clean:
        if allow_root:
            return base, Path(".")
        raise ValueError("File path is required.")
    rel = Path(clean)
    if rel.is_absolute() or ".." in rel.parts:
        raise ValueError("Path traversal outside the workspace is blocked.")
    if file_types.is_ignored_relpath(rel):
        raise ValueError(f"Access to secret, ignored, or internal path '{clean}' is blocked.")
    target = (base / rel).resolve()
    if not target.is_relative_to(base):
        raise ValueError("Path escapes workspace boundary.")
    cur = base
    for part in rel.parts:
        cur = cur / part
        if _is_link(cur):
            raise ValueError("Symbolic links cannot be accessed by agent tools.")
    return target, rel

def tool_list_files(workspace_dir: Path, path: str = "", max_depth: int = 3) -> tuple[bool, str, str]:
    target, _ = _safe_rel_target(workspace_dir, path, allow_root=True)
    if not target.is_dir():
        return False, f"Directory not found: {path or '.'}", ""
    base, depth_cap, entries = workspace_dir.resolve(), max(1, min(6, int(max_depth or 3))), []
    for p in sorted(target.rglob("*")):
        if len(entries) >= 160:
            entries.append("... (truncated at 160 entries)")
            break
        if _is_link(p):
            continue
        try:
            rel = p.resolve().relative_to(base)
        except (OSError, ValueError):
            continue
        if len(rel.parts) > depth_cap or file_types.is_ignored_relpath(rel):
            continue
        entries.append(rel.as_posix() + ("/" if p.is_dir() else ""))
    return True, ("\n".join(entries) if entries else "(empty workspace)"), ""


def tool_read_file(workspace_dir: Path, path: str, start_line: int = 1, end_line: int = 180) -> tuple[bool, str, str]:
    target, rel = _safe_rel_target(workspace_dir, path)
    if not target.is_file():
        return False, f"File not found: {rel.as_posix()}", ""
    lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
    s = max(1, int(start_line or 1))
    e = min(len(lines), max(s, int(end_line or (s + 179)), s), s + MAX_READ_LINES - 1)
    numbered = [f"{idx}: {lines[idx - 1]}" for idx in range(s, e + 1)]
    header = f"File: {rel.as_posix()} (lines {s}-{e} of {len(lines)})\n"
    return True, header + "\n".join(numbered), ""


def tool_grep_search(workspace_dir: Path, pattern: str, path: str = "", glob: str = "*") -> tuple[bool, str, str]:
    target, _ = _safe_rel_target(workspace_dir, path, allow_root=True)
    if not (pattern or "").strip():
        return False, "Search pattern is required.", ""
    try:
        rx = re.compile(pattern, re.IGNORECASE)
    except re.error:
        rx = re.compile(re.escape(pattern), re.IGNORECASE)
    base, hits = workspace_dir.resolve(), []
    files = [target] if target.is_file() else sorted(target.rglob("*"))
    for fp in files:
        if len(hits) >= 60:
            break
        if _is_link(fp) or not fp.is_file():
            continue
        try:
            rel = fp.resolve().relative_to(base)
        except (OSError, ValueError):
            continue
        if file_types.is_ignored_relpath(rel) or (glob and glob != "*" and not fnmatch.fnmatch(rel.name, glob)):
            continue
        if fp.stat().st_size > MAX_WRITE_BYTES:
            continue
        for i, ln in enumerate(fp.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if rx.search(ln):
                hits.append(f"{rel.as_posix()}:{i}: {ln.strip()[:180]}")
                if len(hits) >= 60:
                    break
    return True, ("\n".join(hits) if hits else f"No matches for '{pattern}'."), ""

def tool_edit_file(workspace_dir: Path, path: str, target: str, replacement: str, snaps: dict[str, hc.CheckpointFileSnap]) -> tuple[bool, str, str]:
    fp, rel = _safe_rel_target(workspace_dir, path)
    if not fp.is_file():
        return False, f"File not found: {rel.as_posix()}", ""
    if not target:
        return False, "edit_file requires a non-empty exact 'target' text.", ""
    with fp.open("r", encoding="utf-8", errors="replace", newline="") as fh:
        before = fh.read()
    use_crlf = "\r\n" in before and "\r\n" not in target
    t_match = target.replace("\n", "\r\n") if use_crlf else target
    r_match = replacement.replace("\r\n", "\n").replace("\n", "\r\n") if use_crlf else replacement
    count = before.count(t_match)
    if count == 0:
        return False, f"Target snippet not found in {rel.as_posix()}. Re-read lines before editing.", ""
    if count > 1:
        return False, f"Target snippet matched {count} times in {rel.as_posix()}; include more surrounding lines.", ""
    after = before.replace(t_match, r_match, 1)
    checkpoints.snapshot_before_write(snaps, workspace_dir, rel.as_posix())
    atomic_write_bytes(fp, after.encode("utf-8"))
    diff = "".join(difflib.unified_diff(before.splitlines(keepends=True), after.splitlines(keepends=True), fromfile=f"a/{rel.as_posix()}", tofile=f"b/{rel.as_posix()}", n=2))[:6000]
    return True, f"Updated {rel.as_posix()} cleanly.", diff


def tool_write_file(workspace_dir: Path, path: str, content: str, snaps: dict[str, hc.CheckpointFileSnap]) -> tuple[bool, str, str]:
    fp, rel = _safe_rel_target(workspace_dir, path)
    raw = str(content or "")
    if len(raw.encode("utf-8")) > MAX_WRITE_BYTES:
        return False, "File exceeds 512 KB agent write limit.", ""
    existed = fp.is_file()
    before = fp.read_text(encoding="utf-8", errors="replace") if existed else ""
    checkpoints.snapshot_before_write(snaps, workspace_dir, rel.as_posix())
    fp.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_text(fp, raw)
    diff = "".join(difflib.unified_diff(before.splitlines(keepends=True), raw.splitlines(keepends=True), fromfile=f"a/{rel.as_posix()}", tofile=f"b/{rel.as_posix()}", n=2))[:6000]
    return True, f"{'Updated' if existed else 'Created'} {rel.as_posix()} ({len(raw.splitlines())} lines).", diff
