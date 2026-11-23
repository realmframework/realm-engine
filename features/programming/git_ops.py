"""Read-only Git inspector & Autonomy-gated local commit helper (shell=False)."""

from __future__ import annotations

import subprocess
from pathlib import Path

_MAX_DIFF_CHARS = 24_000


def _run_git(cwd: Path, args: list[str], timeout: float = 8.0) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(
            ["git", *args], cwd=str(cwd), capture_output=True, text=True, timeout=timeout, check=False,
        )
        return proc.returncode, proc.stdout, proc.stderr
    except (OSError, subprocess.SubprocessError) as exc:
        return 1, "", str(exc)


def git_overview(cwd: Path) -> dict[str, object]:
    """Read-only repository state (branch, changed files, unified diff & recent commits)."""
    if not cwd.is_dir():
        return {"is_repo": False, "branch": "", "changes": [], "diff": "", "commits": []}
    rc, out, _ = _run_git(cwd, ["rev-parse", "--is-inside-work-tree"])
    if rc != 0 or out.strip().lower() != "true":
        return {"is_repo": False, "branch": "", "changes": [], "diff": "", "commits": []}

    _, br_out, _ = _run_git(cwd, ["rev-parse", "--abbrev-ref", "HEAD"])
    branch = br_out.strip() or "HEAD"
    _, st_out, _ = _run_git(cwd, ["status", "--porcelain=v1"])
    changes: list[dict[str, str]] = []
    for line in st_out.splitlines():
        if len(line) >= 4:
            changes.append({"status": line[:2].strip() or "M", "path": line[3:].strip()})

    rc_d, diff_out, _ = _run_git(cwd, ["diff", "HEAD"])
    if rc_d != 0:
        _, diff_out, _ = _run_git(cwd, ["diff"])
    if len(diff_out) > _MAX_DIFF_CHARS:
        diff_out = diff_out[:_MAX_DIFF_CHARS] + "\n... [diff truncated]"

    _, log_out, _ = _run_git(cwd, ["log", "-n", "8", "--pretty=format:%h|%ad|%s", "--date=short"])
    commits: list[dict[str, str]] = []
    for line in log_out.splitlines():
        parts = line.split("|", 2)
        if len(parts) == 3:
            commits.append({"hash": parts[0], "date": parts[1], "subject": parts[2]})

    return {
        "is_repo": True, "branch": branch, "clean": len(changes) == 0,
        "change_count": len(changes), "changes": changes[:80], "diff": diff_out, "commits": commits,
    }


def stage_and_commit(cwd: Path, message: str) -> dict[str, object]:
    """Tier 3 action: stage local changes & create a local git commit (never pushes)."""
    clean_msg = message.strip().splitlines()[0][:200]
    if len(clean_msg) < 3:
        raise ValueError("Commit message must be at least 3 characters.")
    info = git_overview(cwd)
    if not info.get("is_repo"):
        raise ValueError("Active folder is not a Git repository.")
    if info.get("clean"):
        raise ValueError("Working tree is already clean — nothing to commit.")
    rc_add, _, err_add = _run_git(cwd, ["add", "-A"], timeout=15.0)
    if rc_add != 0:
        raise ValueError(f"git add failed: {err_add.strip() or 'unknown error'}")
    rc_c, out_c, err_c = _run_git(cwd, ["commit", "-m", clean_msg], timeout=20.0)
    if rc_c != 0:
        raise ValueError(f"git commit failed: {(err_c or out_c).strip() or 'unknown error'}")
    _, sha, _ = _run_git(cwd, ["rev-parse", "--short", "HEAD"])
    return {"hash": sha.strip(), "message": clean_msg, "output": (out_c or err_c).strip()[:1000]}
