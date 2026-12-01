"""Safe Git inspector & VS Code-style stage/unstage/discard/commit/sync helpers (shell=False)."""
from __future__ import annotations

import subprocess
from pathlib import Path

from core.subprocess_utils import run_utf8, safe_git_argv, sanitized_subprocess_env

_MAX_DIFF_CHARS = 24_000

def _run_git(cwd: Path, args: list[str], timeout: float = 10.0, *, allow_remote: bool = False) -> tuple[int, str, str]:
    try:
        proc = run_utf8(safe_git_argv(args, allow_remote=allow_remote), cwd=cwd, timeout=timeout, env=sanitized_subprocess_env(), check=False)
        return proc.returncode, proc.stdout, proc.stderr
    except (OSError, subprocess.SubprocessError) as exc:
        return 1, "", str(exc)

def _repo_root(cwd: Path) -> Path | None:
    if not cwd.is_dir():
        return None
    rc, out, _ = _run_git(cwd, ["rev-parse", "--show-toplevel"])
    return Path(out.strip()).resolve() if rc == 0 and out.strip() else None

def _safe_rel_path(cwd: Path, raw_path: str) -> tuple[Path, str]:
    clean = raw_path.strip().replace("\\", "/")
    if not clean or clean.startswith(("-", "/")) or ".." in clean.split("/") or "\x00" in clean:
        raise ValueError("Invalid repository file path.")
    if (root := _repo_root(cwd)) is None:
        raise ValueError("Active folder is not a Git repository.")
    candidate = (root / clean).resolve()
    if candidate != root and root not in candidate.parents:
        raise ValueError("File path escapes repository root.")
    return root, clean

def _ahead_behind(cwd: Path) -> tuple[str, int, int]:
    rc_u, up, _ = _run_git(cwd, ["rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"])
    if rc_u != 0 or not up.strip():
        _, rem, _ = _run_git(cwd, ["remote"])
        return (rem.strip().splitlines()[0].strip() if rem.strip() else ""), 0, 0
    upstream = up.strip()
    rc_ab, ab, _ = _run_git(cwd, ["rev-list", "--left-right", "--count", f"{upstream}...HEAD"])
    parts = ab.strip().split() if rc_ab == 0 else []
    behind, ahead = (int(parts[0]), int(parts[1])) if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit() else (0, 0)
    return upstream, ahead, behind

def git_overview(cwd: Path) -> dict[str, object]:
    """Read-only repository state: branch, remote ahead/behind, staged/unstaged trees, diff & commits."""
    if _repo_root(cwd) is None:
        return {"is_repo": False, "branch": "", "remote": "", "ahead": 0, "behind": 0, "clean": True, "change_count": 0, "staged": [], "unstaged": [], "changes": [], "diff": "", "commits": []}
    branch = _run_git(cwd, ["rev-parse", "--abbrev-ref", "HEAD"])[1].strip() or "HEAD"
    remote, ahead, behind = _ahead_behind(cwd)
    staged, unstaged, changes = [], [], []
    for line in _run_git(cwd, ["status", "--porcelain=v1", "-uall"])[1].splitlines():
        if len(line) < 4:
            continue
        x, y, rel = line[0], line[1], line[3:].strip().strip('"')
        rel = rel.split(" -> ", 1)[1].strip('"') if " -> " in rel else rel
        changes.append({"status": (x + y).strip() or "M", "path": rel})
        if x == "?" and y == "?":
            unstaged.append({"status": "U", "path": rel})
        else:
            if x not in {" ", "?"}:
                staged.append({"status": x, "path": rel})
            if y not in {" ", "?"}:
                unstaged.append({"status": y, "path": rel})
    rc_d, diff_out, _ = _run_git(cwd, ["diff", "--no-ext-diff", "HEAD"])
    if rc_d != 0:
        _, diff_out, _ = _run_git(cwd, ["diff", "--no-ext-diff"])
    if len(diff_out) > _MAX_DIFF_CHARS:
        diff_out = diff_out[:_MAX_DIFF_CHARS] + "\n... [diff truncated]"
    commits = [{"hash": p[0], "date": p[1], "subject": p[2], "refs": p[3] if len(p) > 3 else ""} for ln in _run_git(cwd, ["log", "-n", "12", "--pretty=format:%h|%ar|%s|%D"])[1].splitlines() if len(p := ln.split("|", 3)) >= 3]
    return {
        "is_repo": True, "branch": branch, "remote": remote, "ahead": ahead, "behind": behind,
        "clean": len(changes) == 0, "change_count": len(changes),
        "staged": staged[:80], "unstaged": unstaged[:80], "changes": changes[:80], "diff": diff_out, "commits": commits,
    }

def git_file_diff(cwd: Path, rel_path: str = "", *, staged: bool = False, commit_hash: str = "") -> str:
    """Return unified diff for one changed file, staged file, or a specific commit hash."""
    if _repo_root(cwd) is None:
        raise ValueError("Active folder is not a Git repository.")
    if commit_hash:
        clean_h = commit_hash.strip()
        if not clean_h or len(clean_h) > 40 or not all(c in "0123456789abcdefABCDEF" for c in clean_h):
            raise ValueError("Invalid commit hash.")
        return _run_git(cwd, ["show", "--no-ext-diff", "--stat", "--patch", clean_h])[1][:_MAX_DIFF_CHARS]
    root, safe = _safe_rel_path(cwd, rel_path)
    out = _run_git(cwd, ["diff", "--no-ext-diff", "--cached", "--", safe] if staged else ["diff", "--no-ext-diff", "--", safe])[1]
    if not out and not staged and (fp := root / safe).is_file() and not fp.is_symlink():
        lines = fp.read_text(encoding="utf-8", errors="replace")[:_MAX_DIFF_CHARS].splitlines()
        out = f"--- /dev/null\n+++ b/{safe}\n@@ -0,0 +1,{len(lines)} @@\n" + "\n".join("+" + ln for ln in lines)
    return out[:_MAX_DIFF_CHARS]

def stage_paths(cwd: Path, rel_path: str = "", *, stage_all: bool = False) -> None:
    if _repo_root(cwd) is None:
        raise ValueError("Active folder is not a Git repository.")
    args = ["add", "-A"] if stage_all or not rel_path.strip() else ["add", "--", _safe_rel_path(cwd, rel_path)[1]]
    rc, _, err = _run_git(cwd, args, timeout=15.0)
    if rc != 0:
        raise ValueError(f"git add failed: {err.strip() or 'unknown error'}")

def unstage_paths(cwd: Path, rel_path: str = "", *, unstage_all: bool = False) -> None:
    if _repo_root(cwd) is None:
        raise ValueError("Active folder is not a Git repository.")
    safe = "" if unstage_all or not rel_path.strip() else _safe_rel_path(cwd, rel_path)[1]
    rc, _, err = _run_git(cwd, ["restore", "--staged", "."] if not safe else ["restore", "--staged", "--", safe], timeout=15.0)
    if rc != 0:
        rc2, _, err2 = _run_git(cwd, ["reset", "HEAD"] if not safe else ["reset", "HEAD", "--", safe], timeout=15.0)
        if rc2 != 0:
            raise ValueError(f"git unstage failed: {(err2 or err).strip() or 'unknown error'}")

def discard_path(cwd: Path, rel_path: str) -> None:
    root, safe = _safe_rel_path(cwd, rel_path)
    if _run_git(cwd, ["ls-files", "--error-unmatch", "--", safe])[0] == 0:
        rc, _, err = _run_git(cwd, ["checkout", "--", safe])
        if rc != 0:
            raise ValueError(f"git discard failed: {err.strip() or 'unknown error'}")
    elif (target := (root / safe).resolve()).is_file() and not target.is_symlink() and root in target.parents:
        target.unlink()

def stage_and_commit(cwd: Path, message: str, *, stage_all: bool = True) -> dict[str, object]:
    """Create a local git commit (commits staged files, or stages all when none are staged)."""
    clean_msg = message.strip().splitlines()[0][:200]
    if len(clean_msg) < 3:
        raise ValueError("Commit message must be at least 3 characters.")
    info = git_overview(cwd)
    if not info.get("is_repo"):
        raise ValueError("Active folder is not a Git repository.")
    if info.get("clean"):
        raise ValueError("Working tree is already clean — nothing to commit.")
    staged_list = info.get("staged")
    if stage_all or not (isinstance(staged_list, list) and staged_list):
        stage_paths(cwd, stage_all=True)
    rc_c, out_c, err_c = _run_git(cwd, ["commit", "-m", clean_msg], timeout=20.0)
    if rc_c != 0:
        raise ValueError(f"git commit failed: {(err_c or out_c).strip() or 'unknown error'}")
    return {"hash": _run_git(cwd, ["rev-parse", "--short", "HEAD"])[1].strip(), "message": clean_msg, "output": (out_c or err_c).strip()[:1000]}

def sync_remote(cwd: Path, action: str) -> dict[str, str]:
    """Execute explicit user fetch, pull --ff-only, or push against the configured Git remote."""
    if _repo_root(cwd) is None:
        raise ValueError("Active folder is not a Git repository.")
    if (cmd := {"fetch": ["fetch", "--prune"], "pull": ["pull", "--ff-only"], "push": ["push"]}.get(action)) is None:
        raise ValueError(f"Unsupported git sync action: {action}")
    rc, out, err = _run_git(cwd, cmd, timeout=30.0, allow_remote=True)
    if rc != 0:
        raise ValueError(f"git {action} failed: {(err or out).strip() or 'check remote & credentials'}")
    return {"action": action, "output": (out or err or f"git {action} succeeded").strip()[:1000]}
