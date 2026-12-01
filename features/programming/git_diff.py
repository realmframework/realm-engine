"""Side-by-side & commit-file Git diff helpers for VS Code-style center diff tabs (shell=False)."""

from __future__ import annotations

from pathlib import Path

from features.programming import git_ops

_MAX_SIDE_CHARS = 120_000


def _valid_hash(raw: str) -> str:
    clean = raw.strip()
    if not clean or len(clean) > 40 or not all(c in "0123456789abcdefABCDEF" for c in clean):
        raise ValueError("Invalid commit hash.")
    return clean


def _git_show_text(cwd: Path, rev_spec: str) -> str:
    rc, out, _ = git_ops._run_git(cwd, ["show", rev_spec], timeout=8.0)
    if rc != 0:
        return ""
    if "\x00" in out[:4096]:
        return "[Binary file]"
    return out[:_MAX_SIDE_CHARS]


def git_commit_files(cwd: Path, commit_hash: str) -> list[dict[str, str]]:
    """List files changed in a commit with single-letter Git status (M/A/D/R)."""
    if git_ops._repo_root(cwd) is None:
        raise ValueError("Active folder is not a Git repository.")
    clean_h = _valid_hash(commit_hash)
    rc, out, _ = git_ops._run_git(cwd, ["diff-tree", "--no-commit-id", "--name-status", "-r", "--root", clean_h])
    if rc != 0:
        return []
    files: list[dict[str, str]] = []
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        status = (parts[0].strip()[:1] or "M").upper()
        path = parts[-1].strip().strip('"')
        if path:
            files.append({"status": status, "path": path})
    return files[:150]


def git_file_compare(cwd: Path, rel_path: str = "", *, staged: bool = False, commit_hash: str = "") -> dict[str, object]:
    """Return unified diff plus before/after file contents for side-by-side & inline diff tabs."""
    if git_ops._repo_root(cwd) is None:
        raise ValueError("Active folder is not a Git repository.")
    if commit_hash:
        clean_h = _valid_hash(commit_hash)
        rc_p, par_out, _ = git_ops._run_git(cwd, ["rev-parse", "--short", f"{clean_h}^"])
        parent_short = par_out.strip() if rc_p == 0 else ""
        if rel_path.strip():
            _, safe = git_ops._safe_rel_path(cwd, rel_path)
            left_text = _git_show_text(cwd, f"{clean_h}^:{safe}") if parent_short else ""
            right_text = _git_show_text(cwd, f"{clean_h}:{safe}")
            diff_txt = git_ops._run_git(cwd, ["show", "--patch", "--format=", clean_h, "--", safe])[1][:24_000]
            return {
                "path": safe, "commit": clean_h, "parent_hash": parent_short,
                "left_label": parent_short or "Empty", "right_label": clean_h[:7],
                "left_text": left_text, "right_text": right_text, "diff": diff_txt,
            }
        return {
            "path": "", "commit": clean_h, "parent_hash": parent_short,
            "left_label": parent_short or "Empty", "right_label": clean_h[:7],
            "left_text": "", "right_text": "",
            "diff": git_ops.git_file_diff(cwd, "", staged=False, commit_hash=clean_h),
            "files": git_commit_files(cwd, clean_h),
        }
    root, safe = git_ops._safe_rel_path(cwd, rel_path)
    diff_txt = git_ops.git_file_diff(cwd, safe, staged=staged)
    if staged:
        left_text = _git_show_text(cwd, f"HEAD:{safe}")
        right_text = _git_show_text(cwd, f":{safe}")
        return {
            "path": safe, "commit": "", "parent_hash": "",
            "left_label": "HEAD", "right_label": "Staged",
            "left_text": left_text, "right_text": right_text, "diff": diff_txt,
        }
    left_text = _git_show_text(cwd, f":{safe}") or _git_show_text(cwd, f"HEAD:{safe}")
    fp = (root / safe).resolve()
    right_text = ""
    if fp.is_file() and not fp.is_symlink() and (fp == root or root in fp.parents):
        raw_bytes = fp.read_bytes()[:_MAX_SIDE_CHARS]
        right_text = "[Binary file]" if b"\x00" in raw_bytes[:4096] else raw_bytes.decode("utf-8", errors="replace")
    return {
        "path": safe, "commit": "", "parent_hash": "",
        "left_label": "Index / HEAD", "right_label": "Working Tree",
        "left_text": left_text, "right_text": right_text, "diff": diff_txt,
    }
