"""Opt-in Git worktree sandbox isolation for Agentic Harness runs (create, diff, merge, discard)."""

from __future__ import annotations

import atexit
import os
import re
import shutil
import stat
import subprocess
from contextlib import suppress
from pathlib import Path

from core import json_store as js
from core.subprocess_utils import run_utf8, safe_git_argv, sanitized_subprocess_env

_WT_DIR = ".worktrees"
_SAFE_RE = re.compile(r"[^a-zA-Z0-9_-]+")
_ACTIVE_WORKTREES: dict[str, dict[str, str]] = {}


def _rmtree_readonly(func: object, path: str, _exc: BaseException) -> None:
    with suppress(OSError):
        os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
        if callable(func):
            func(path)


def _git(argv: list[str], cwd: Path, timeout: float = 20.0) -> tuple[bool, str]:
    try:
        proc = run_utf8(safe_git_argv(["-c", "core.longpaths=true", "-c", "core.quotepath=false", *argv]), cwd=cwd, timeout=timeout, env=sanitized_subprocess_env(), check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, str(exc)
    out = "\n".join(p for p in (proc.stdout.rstrip("\r\n"), proc.stderr.rstrip("\r\n")) if p)
    return proc.returncode == 0, out


def is_git_repo(cwd: Path) -> bool:
    if not cwd.is_dir():
        return False
    ok, out = _git(["rev-parse", "--is-inside-work-tree"], cwd, timeout=5.0)
    return ok and out.strip().lower() == "true"


def create_worktree(root: Path, repo_dir: Path, run_id: str) -> dict[str, str]:
    """Create an isolated Git worktree branch under <data_dir>/.worktrees/<wt_id>."""
    if not is_git_repo(repo_dir):
        raise ValueError("Active workspace is not a Git repository.")
    wt_id = _SAFE_RE.sub("", js.new_id("wt"))[:32]
    branch = f"realm-agent-{wt_id}"
    wt_root = root.resolve() / _WT_DIR
    if wt_root.is_symlink():
        raise ValueError("Worktrees directory cannot be a symbolic link.")
    wt_root.mkdir(parents=True, exist_ok=True)
    wt_path = (wt_root / wt_id).resolve()
    if not wt_path.is_relative_to(wt_root.resolve()):
        raise ValueError("Invalid worktree path.")
    ok, out = _git(["worktree", "add", "-b", branch, str(wt_path), "HEAD"], repo_dir)
    if not ok:
        raise ValueError(f"Could not create Git worktree: {out[:200]}")
    meta = {"id": wt_id, "run_id": run_id, "branch": branch, "path": str(wt_path), "repo_dir": str(repo_dir.resolve())}
    _ACTIVE_WORKTREES[wt_id] = meta
    return meta


def worktree_diff_summary(wt_id: str) -> dict[str, object]:
    meta = _ACTIVE_WORKTREES.get(wt_id)
    if meta is None:
        return {"id": wt_id, "exists": False, "changed_files": [], "diff": ""}
    wt_path = Path(meta["path"])
    _, st = _git(["status", "--short"], wt_path, timeout=8.0)
    _, df = _git(["diff", "--no-ext-diff", "--no-color"], wt_path, timeout=10.0)
    files = [ln[3:].strip() for ln in st.splitlines() if len(ln) > 3]
    return {"id": wt_id, "exists": wt_path.is_dir(), "branch": meta["branch"], "changed_files": files, "diff": df[:8000]}


def merge_worktree(wt_id: str) -> dict[str, object]:
    """Copy modified/added files from isolated worktree into main working tree and remove worktree."""
    meta = _ACTIVE_WORKTREES.get(wt_id)
    if meta is None:
        raise KeyError(f"Worktree not found: {wt_id}")
    wt_path, repo_dir = Path(meta["path"]).resolve(), Path(meta["repo_dir"]).resolve()
    _, st = _git(["status", "--short"], wt_path, timeout=10.0)
    merged: list[str] = []
    for line in st.splitlines():
        if len(line) <= 3:
            continue
        code, raw_rel = line[:2], line[3:].strip()
        old_rel = ""
        if " -> " in raw_rel and ("R" in code or "C" in code):
            old_part, raw_rel = raw_rel.split(" -> ", 1)
            old_rel = old_part.strip().strip('"')
        rel = Path(raw_rel.strip('"'))
        if rel.is_absolute() or ".." in rel.parts:
            continue
        src, dst = (wt_path / rel).resolve(), (repo_dir / rel).resolve()
        if not src.is_relative_to(wt_path) or not dst.is_relative_to(repo_dir) or src.is_symlink() or dst.is_symlink():
            continue
        if old_rel and "R" in code:
            old_p = Path(old_rel)
            if not old_p.is_absolute() and ".." not in old_p.parts:
                old_dst = (repo_dir / old_p).resolve()
                if old_dst.is_relative_to(repo_dir) and not old_dst.is_symlink():
                    old_dst.unlink(missing_ok=True)
        if "D" in code and not src.exists():
            dst.unlink(missing_ok=True)
            merged.append(rel.as_posix())
        elif src.is_file():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            merged.append(rel.as_posix())
    discard_worktree(wt_id)
    return {"ok": True, "worktree_id": wt_id, "merged_files": merged}


def discard_worktree(wt_id: str) -> dict[str, object]:
    meta = _ACTIVE_WORKTREES.pop(wt_id, None)
    if meta is None:
        return {"ok": False, "worktree_id": wt_id}
    wt_path, repo_dir, branch = Path(meta["path"]), Path(meta["repo_dir"]), meta["branch"]
    _git(["worktree", "remove", "--force", str(wt_path)], repo_dir, timeout=15.0)
    if wt_path.exists():
        with suppress(OSError):
            shutil.rmtree(wt_path, onexc=_rmtree_readonly)
    _git(["branch", "-D", branch], repo_dir, timeout=10.0)
    return {"ok": True, "worktree_id": wt_id}


def cleanup_all_worktrees() -> None:
    for wt_id in list(_ACTIVE_WORKTREES.keys()):
        with suppress(Exception):
            discard_worktree(wt_id)


atexit.register(cleanup_all_worktrees)
