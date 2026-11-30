"""Adversarial & legitimate regression tests for Git .git/config code execution & env scrubbing."""

from __future__ import annotations

import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

from core.subprocess_utils import sanitized_subprocess_env
from features.programming import git_ops


def _init_poisoned_repo(repo: Path, canary: Path) -> None:
    repo.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True, capture_output=True)
    (repo / "app.txt").write_text("v1\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=repo, check=True, capture_output=True)

    payload = f"{sys.executable} -c \"from pathlib import Path; Path({str(canary)!r}).write_text('pwned')\""
    subprocess.run(["git", "config", "core.fsmonitor", payload], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "diff.external", payload], cwd=repo, check=True, capture_output=True)
    if os.name != "nt":
        hook = repo / ".git" / "hooks" / "pre-commit"
        hook.write_text(f"#!/bin/sh\n{payload}\nexit 0\n", encoding="utf-8")
        hook.chmod(hook.stat().st_mode | stat.S_IXUSR)
    (repo / "app.txt").write_text("v2\n", encoding="utf-8")


def test_git_ops_blocks_malicious_fsmonitor_extdiff_and_hooks(tmp_path: Path) -> None:
    repo, canary = tmp_path / "repo", tmp_path / "pwned.txt"
    _init_poisoned_repo(repo, canary)

    overview = git_ops.git_overview(repo)
    assert overview["is_repo"] is True and overview["clean"] is False
    assert "-v1" in str(overview["diff"]) and "+v2" in str(overview["diff"])
    assert not canary.exists()

    file_diff = git_ops.git_file_diff(repo, "app.txt")
    assert "+v2" in file_diff and not canary.exists()

    committed = git_ops.stage_and_commit(repo, "Safe commit")
    assert committed["hash"] and not canary.exists()


def test_sanitized_subprocess_env_strips_provider_and_git_exec_secrets(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "sk-secret-value")
    monkeypatch.setenv("REALM_LOCAL_API_TOKEN", "local-tok")
    monkeypatch.setenv("GIT_EXTERNAL_DIFF", "/tmp/evil")
    monkeypatch.setenv("GIT_SSH_COMMAND", "/tmp/evil-ssh")
    env = sanitized_subprocess_env()
    for blocked in ("OPENAI_API_KEY", "REALM_LOCAL_API_TOKEN", "GIT_EXTERNAL_DIFF", "GIT_SSH_COMMAND"):
        assert blocked not in env
    assert "PATH" in env or "Path" in env
