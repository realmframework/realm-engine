"""Adversarial & legitimate regression tests for Agent Harness P1 approval binding & live lock."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

from core import contracts
from core import harness_contracts as hc
from features.agent_harness import engine


def test_p1_harness_approval_requires_matching_token_call_id_area_and_binds_mcp_target(tmp_path: Path) -> None:
    ws = tmp_path / "proj"
    ws.mkdir()
    step_n = {"n": 0}
    mcp_calls: list[dict[str, object]] = []

    async def fake_llm(_m: list[dict[str, Any]], _t: list[dict[str, Any]], _c: contracts.TutorConfig, **_kw: Any) -> dict[str, object]:
        step_n["n"] += 1
        if step_n["n"] == 1:
            return {"text": "", "thinking": "", "tool_calls": [{"id": "call_mcp_1", "name": "mcp_tool", "arguments": {"server_id": "srv1", "tool_name": "ping", "arguments": {}}}], "usage": {}}
        return {"text": "Done.", "thinking": "", "tool_calls": [], "usage": {}}

    target = {"transport": "stdio", "command": "python3", "args": ["-V"]}
    cbs = {
        "mcp_target": lambda _sid: target,
        "mcp_tool": lambda **kw: mcp_calls.append(kw) or "pong",
    }
    cfg = contracts.WorkspaceConfig(knowledge_dir="proj")
    t_cfg = contracts.TutorConfig(provider="ollama", model="qwen3:8b")

    async def _run() -> list[dict[str, object]]:
        out: list[dict[str, object]] = []
        async for ev in engine.run_harness_stream(hc.HarnessRunRequest(goal="Call MCP", auto_verify=False), tmp_path, "proj", ws, cfg, t_cfg, fake_llm, cbs):
            out.append(ev)
            if ev.get("event") == "approval_required":
                rid, cid, tok = str(ev["run_id"]), str(ev["call_id"]), str(ev["token"])
                assert ev.get("destination") == target
                # Wrong token, wrong call_id, and wrong area must all be rejected
                assert engine.resolve_approval(rid, True, call_id=cid, token="wrong", area="proj") is False
                assert engine.resolve_approval(rid, True, call_id="other_call", token=tok, area="proj") is False
                assert engine.resolve_approval(rid, True, call_id=cid, token=tok, area="other_area") is False
                # Exact match succeeds once; replay is rejected
                assert engine.resolve_approval(rid, True, call_id=cid, token=tok, area="proj") is True
                assert engine.resolve_approval(rid, True, call_id=cid, token=tok, area="proj") is False
        return out

    events = asyncio.run(_run())
    assert len(mcp_calls) == 1 and mcp_calls[0]["expected_target"] == target
    assert any(e.get("event") == "run_done" and e.get("status") == "completed" for e in events)


def test_p1_harness_rechecks_strict_local_only_before_every_step(tmp_path: Path) -> None:
    ws = tmp_path / "proj"
    ws.mkdir()
    (ws / "a.py").write_text("x = 1\n", encoding="utf-8")
    state = {"cfg": contracts.WorkspaceConfig(knowledge_dir="proj", strict_local_only=False), "calls": 0}

    async def fake_llm(_m: list[dict[str, Any]], _t: list[dict[str, Any]], _c: contracts.TutorConfig, **_kw: Any) -> dict[str, object]:
        state["calls"] += 1
        # User enables strict_local_only while step 1 is running
        state["cfg"] = contracts.WorkspaceConfig(knowledge_dir="proj", strict_local_only=True)
        return {"text": "", "thinking": "", "tool_calls": [{"id": "c1", "name": "read_file", "arguments": {"path": "a.py"}}], "usage": {}}

    t_cfg = contracts.TutorConfig(provider="openai", model="gpt-4o-mini", api_key="sk-test")

    async def _run() -> list[dict[str, object]]:
        return [ev async for ev in engine.run_harness_stream(hc.HarnessRunRequest(goal="Inspect", auto_verify=False), tmp_path, "proj", ws, state["cfg"], t_cfg, fake_llm, {}, get_config=lambda: state["cfg"])]

    events = asyncio.run(_run())
    assert state["calls"] == 1
    assert any(e.get("event") == "run_error" for e in events)
