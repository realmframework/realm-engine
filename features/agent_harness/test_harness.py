"""Tests for REALM Agentic Harness Core: tool loop, fallback JSON, Tier 3 gate, checkpoints, hooks & worktrees."""

from __future__ import annotations

import asyncio
import subprocess
from pathlib import Path
from typing import Any

from core import autonomy, contracts, harness_hooks
from core import harness_contracts as hc
from features.agent_harness import (
    checkpoints,
    engine,
    subagents,
    tools_fs,
    worktrees,
)


def test_secret_path_and_symlink_guards(tmp_path: Path) -> None:
    (tmp_path / ".env").write_text("SECRET=123", encoding="utf-8")
    (tmp_path / "ok.py").write_text("x = 1\n", encoding="utf-8")
    try:
        tools_fs.tool_read_file(tmp_path, ".env")
        raise AssertionError("Should have blocked .env")
    except ValueError:
        pass
    ok, txt, _ = tools_fs.tool_read_file(tmp_path, "ok.py")
    assert ok and "1: x = 1" in txt


def test_multistep_loop_edit_checkpoint_rewind_and_subagent(tmp_path: Path) -> None:
    ws = tmp_path / "proj"
    ws.mkdir()
    (ws / "calc.py").write_text("def add(a, b):\n    return a - b\n", encoding="utf-8")

    step_n = {"n": 0}

    async def fake_llm(messages: list[dict[str, Any]], _tools: list[dict[str, Any]], _cfg: contracts.TutorConfig, **_kw: Any) -> dict[str, object]:
        step_n["n"] += 1
        if step_n["n"] == 1:
            return {"text": "", "thinking": "Reading calc.py", "tool_calls": [
                {"id": "c1", "name": "update_plan", "arguments": {"steps": [{"title": "Fix add()", "status": "in_progress"}]}},
                {"id": "c2", "name": "read_file", "arguments": {"path": "calc.py"}},
            ], "usage": {"cache_read_tokens": 120}}
        if step_n["n"] == 2:
            return {"text": "", "thinking": "", "tool_calls": [
                {"id": "c3", "name": "edit_file", "arguments": {"path": "calc.py", "target": "return a - b", "replacement": "return a + b"}},
            ], "usage": {"cache_read_tokens": 240}}
        return {"text": "Fixed add() in calc.py.", "thinking": "", "tool_calls": [], "usage": {"cache_read_tokens": 300}}

    cfg = contracts.WorkspaceConfig(knowledge_dir="proj")
    t_cfg = contracts.TutorConfig(provider="ollama", model="qwen3:8b")
    req = hc.HarnessRunRequest(goal="Fix add bug", auto_verify=False, max_steps=6)

    async def _run() -> list[dict[str, object]]:
        return [ev async for ev in engine.run_harness_stream(req, tmp_path, "proj", ws, cfg, t_cfg, fake_llm, {})]

    events = asyncio.run(_run())
    assert any(e.get("event") == "plan_update" for e in events)
    assert any(e.get("event") == "checkpoint_saved" for e in events)
    assert "return a + b" in (ws / "calc.py").read_text(encoding="utf-8")
    done = [e for e in events if e.get("event") == "run_done"][-1]
    assert int(str(done["cache_read_tokens"])) >= 660

    # Rewind checkpoint restores original buggy line atomically
    cp_id = str([e for e in events if e.get("event") == "checkpoint_saved"][0]["checkpoint"]["id"])  # type: ignore[index]
    rew = checkpoints.rewind_checkpoint(tmp_path, "proj", ws, cp_id)
    assert rew["ok"] is True and "calc.py" in rew["restored"]  # type: ignore[operator]
    assert "return a - b" in (ws / "calc.py").read_text(encoding="utf-8")


def test_tier3_approval_pause_and_hooks_enforcement(tmp_path: Path) -> None:
    ws = tmp_path / "proj"
    ws.mkdir()
    rules = harness_hooks.load_hooks(tmp_path).rules
    assert harness_hooks.evaluate_pre_tool(rules, "run_command", {"command": "rm -rf /"}) is not None
    assert harness_hooks.requires_stop_verification(rules, ["a.py"], verified_ok=False) != ""

    calls_seen = {"n": 0}

    async def fake_llm(_m: list[dict[str, Any]], _t: list[dict[str, Any]], _c: contracts.TutorConfig, **_kw: Any) -> dict[str, object]:
        calls_seen["n"] += 1
        if calls_seen["n"] == 1:
            return {"text": "", "thinking": "", "tool_calls": [{"id": "c_cmd", "name": "run_command", "arguments": {"command": "echo hi"}}], "usage": {}}
        return {"text": "Handled.", "thinking": "", "tool_calls": [], "usage": {}}

    cfg = contracts.WorkspaceConfig(knowledge_dir="proj")
    t_cfg = contracts.TutorConfig(provider="ollama", model="qwen3:8b")
    assert autonomy.load_autonomy_state(tmp_path).workspace_ceiling == "tier_1_2"

    async def _run_with_deny() -> list[dict[str, object]]:
        out: list[dict[str, object]] = []
        async for ev in engine.run_harness_stream(hc.HarnessRunRequest(goal="Run echo", auto_verify=False), tmp_path, "proj", ws, cfg, t_cfg, fake_llm, {}):
            out.append(ev)
            if ev.get("event") == "approval_required":
                engine.resolve_approval(str(ev["run_id"]), approved=False)
        return out

    evs = asyncio.run(_run_with_deny())
    assert any(e.get("event") == "approval_required" and e.get("name") == "run_command" for e in evs)
    assert any(e.get("event") == "tool_done" and "denied" in str(e.get("result", {}).get("output", "")).lower() for e in evs)  # type: ignore[union-attr]


def test_dual_speed_routing_and_git_worktree_lifecycle(tmp_path: Path) -> None:
    cfg = contracts.WorkspaceConfig(knowledge_dir="kb", strict_local_only=True, utility_provider="builtin", utility_model="compact-qwen35-4b")
    primary = contracts.TutorConfig(provider="ollama", model="qwen3:14b")
    u_cfg, lbl = subagents.resolve_utility_tutor_config(cfg, primary)
    assert u_cfg.provider == "builtin" and u_cfg.model == "compact-qwen35-4b" and "utility:" in lbl

    # Cloud utility blocked when strict_local_only is ON
    cfg_cloud = cfg.model_copy(update={"utility_provider": "openai", "utility_model": "gpt-4o-mini"})
    u2, lbl2 = subagents.resolve_utility_tutor_config(cfg_cloud, primary)
    assert u2.model == "qwen3:14b" and lbl2 == "primary"

    # Real Git worktree create -> edit -> diff -> merge
    repo = tmp_path / "gitrepo"
    repo.mkdir()
    subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "t@example.com"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True, capture_output=True)
    (repo / "hello.txt").write_text("v1\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=repo, check=True, capture_output=True)

    meta = worktrees.create_worktree(tmp_path, repo, "run_1")
    (Path(meta["path"]) / "hello.txt").write_text("v2\n", encoding="utf-8")
    summary = worktrees.worktree_diff_summary(meta["id"])
    assert "hello.txt" in summary["changed_files"]  # type: ignore[operator]
    merged = worktrees.merge_worktree(meta["id"])
    assert merged["ok"] is True and (repo / "hello.txt").read_text(encoding="utf-8") == "v2\n"
    assert not Path(meta["path"]).exists()
