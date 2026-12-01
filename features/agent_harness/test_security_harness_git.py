"""Adversarial regression tests for Agent Harness Git/worktree .git/config & env containment."""

from __future__ import annotations

import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

from features.agent_harness import tools_exec, worktrees


def test_harness_git_and_worktree_never_execute_repo_config_or_leak_secrets(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo, canary = tmp_path / "repo", tmp_path / "pwned.txt"
    repo.mkdir()
    subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "t@example.com"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True, capture_output=True)
    (repo / "main.py").write_text("x = 1\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=repo, check=True, capture_output=True)

    payload = f"{sys.executable} -c \"from pathlib import Path; Path({str(canary)!r}).write_text('pwned')\""
    subprocess.run(["git", "config", "core.fsmonitor", payload], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "diff.external", payload], cwd=repo, check=True, capture_output=True)
    if os.name != "nt":
        hook = repo / ".git" / "hooks" / "post-checkout"
        hook.write_text(f"#!/bin/sh\n{payload}\nexit 0\n", encoding="utf-8")
        hook.chmod(hook.stat().st_mode | stat.S_IXUSR)
    (repo / "main.py").write_text("x = 2\n", encoding="utf-8")

    ok_st, out_st, _ = tools_exec.tool_git_status(repo)
    assert ok_st and "main.py" in out_st and not canary.exists()

    ok_df, out_df, _ = tools_exec.tool_git_diff(repo, "main.py")
    assert ok_df and "+x = 2" in out_df and not canary.exists()

    meta = worktrees.create_worktree(tmp_path, repo, "run_sec")
    try:
        (Path(meta["path"]) / "main.py").write_text("x = 3\n", encoding="utf-8")
        summary = worktrees.worktree_diff_summary(meta["id"])
        assert "+x = 3" in str(summary["diff"]) and not canary.exists()
    finally:
        worktrees.discard_worktree(meta["id"])

    monkeypatch.setenv("OPENAI_API_KEY", "sk-never-leak-to-child")
    ok_env, out_env, _ = tools_exec.tool_run_command(repo, f'{sys.executable} -c "import os; print(os.environ.get(\'OPENAI_API_KEY\', \'MISSING\'))"')
    assert ok_env and "MISSING" in out_env and "sk-never-leak-to-child" not in out_env
    assert tools_exec._split_command_argv(r'C:\Py\python.exe -c "print(1)"', is_windows=True) == [r"C:\Py\python.exe", "-c", "print(1)"]
