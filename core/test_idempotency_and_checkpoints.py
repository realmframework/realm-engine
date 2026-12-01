"""Regression tests for pre-tool Agent Harness checkpointing and durable idempotency ledger."""

from __future__ import annotations

import asyncio
import os
from pathlib import Path
from typing import Any

from core import file_types, idempotency
from core.contracts import TutorConfig, WorkspaceConfig
from core.harness_contracts import HarnessRunRequest
from core.workflow_contracts import WorkflowApproval, WorkflowNode
from features.agent_harness import checkpoints, engine
from features.workflows import extra_nodes


def test_pre_tool_checkpoint_survives_mid_run_crash_and_rewinds_cleanly(tmp_path: Path) -> None:
    ws = tmp_path / "kb"
    ws.mkdir()
    (ws / "app.py").write_text("value = 1\n", encoding="utf-8")
    step = {"n": 0}

    async def _crashing_model(msgs: list[dict[str, Any]], tools: list[dict[str, Any]], cfg: TutorConfig, **_kw: Any) -> dict[str, Any]:
        _ = (msgs, tools, cfg)
        step["n"] += 1
        if step["n"] == 1:
            return {"text": "", "thinking": "", "tool_calls": [
                {"id": "c1", "name": "edit_file", "arguments": {"path": "app.py", "target": "value = 1", "replacement": "value = 2"}},
                {"id": "c2", "name": "write_file", "arguments": {"path": "new.txt", "content": "fresh\n"}},
            ], "usage": {}}
        # Confirm checkpoint is ALREADY persisted on disk before step 2 even runs!
        cps = checkpoints.list_checkpoints(tmp_path, "kb")
        assert len(cps) == 1 and sorted(cps[0]["files"]) == ["app.py", "new.txt"]  # type: ignore[arg-type]
        raise RuntimeError("Simulated mid-run crash on step 2")

    async def _run() -> list[dict[str, object]]:
        req = HarnessRunRequest(goal="Update app.py and create new.txt", auto_verify=False)
        cfg = WorkspaceConfig(knowledge_dir="kb", active_dirs=["kb"], strict_local_only=True)
        tcfg = TutorConfig(provider="ollama", model="qwen3:8b")
        return [ev async for ev in engine.run_harness_stream(req, tmp_path, "kb", ws, cfg, tcfg, _crashing_model, {})]

    events = asyncio.run(_run())
    assert any(ev.get("event") == "run_error" for ev in events)
    assert (ws / "app.py").read_text(encoding="utf-8") == "value = 2\n" and (ws / "new.txt").is_file()

    # Rewind using the pre-tool checkpoint persisted before the crash
    cps = checkpoints.list_checkpoints(tmp_path, "kb")
    assert len(cps) == 1
    rewound = checkpoints.rewind_checkpoint(tmp_path, "kb", ws, str(cps[0]["id"]))
    assert rewound["ok"] is True and rewound["restored"] == ["app.py"] and rewound["removed"] == ["new.txt"]
    assert (ws / "app.py").read_text(encoding="utf-8") == "value = 1\n" and not (ws / "new.txt").exists()


def test_idempotency_ledger_persists_deduplicates_and_blocks_in_progress(tmp_path: Path) -> None:
    assert file_types.is_secret_filename(idempotency.IDEMPOTENCY_FILENAME) is True
    key = idempotency.make_idempotency_key("mcp", "srv1", "send", {"a": 1, "b": 2})
    assert key == idempotency.make_idempotency_key("mcp", "srv1", "send", {"b": 2, "a": 1})

    claimed, cached = idempotency.claim_or_replay("mcp", key, root=tmp_path)
    assert claimed is True and cached is None
    if os.name != "nt":
        assert ((tmp_path / idempotency.IDEMPOTENCY_FILENAME).stat().st_mode & 0o777) == 0o600

    # Concurrent / crash-while-in-progress duplicate is blocked
    claimed2, cached2 = idempotency.claim_or_replay("mcp", key, root=tmp_path)
    assert claimed2 is False and cached2 == {"duplicate_in_progress": True}

    # Completing persists secret-scrubbed result across restarts
    idempotency.complete_key("mcp", key, {"output": "ok sk-secret12345678901234567890"}, root=tmp_path)
    claimed3, cached3 = idempotency.claim_or_replay("mcp", key, root=tmp_path)
    assert claimed3 is False and cached3 is not None and "sk-secret" not in str(cached3["output"])

    # Pre-dispatch failure release allows a clean retry
    k2 = idempotency.make_idempotency_key("mcp", "retry_case")
    assert idempotency.claim_or_replay("mcp", k2, root=tmp_path) == (True, None)
    idempotency.release_failed_key("mcp", k2, root=tmp_path)
    assert idempotency.claim_or_replay("mcp", k2, root=tmp_path) == (True, None)


def test_workflow_reviewed_mcp_and_social_atomize_deduplicate_retries(tmp_path: Path) -> None:
    calls: list[str] = []
    approval = WorkflowApproval(
        token="tok_once_1", node_id="n1", server_id="srv", tool_name="post_msg",
        arguments={"text": "hello"}, destination={"url": "https://mcp.example.test"},
    )
    cbs: dict[str, object] = {
        "mcp_reviewed_tool": lambda sid, tn, args, _d: calls.append(f"{sid}.{tn}") or f"sent:{args['text']}",
        "social_atomize": lambda title, body, plats: calls.append(f"soc:{title}") or f"draft:{title}",
    }
    r1 = asyncio.run(extra_nodes.execute_reviewed_mcp(approval, cbs, lambda: False, root=tmp_path))
    r2 = asyncio.run(extra_nodes.execute_reviewed_mcp(approval, cbs, lambda: False, root=tmp_path))
    assert r1[0] == "sent:hello" and r2[0] == "sent:hello" and "Replayed" in r2[1]
    assert calls == ["srv.post_msg"]

    cfg = WorkspaceConfig(strict_local_only=True)
    node = WorkflowNode(id="s1", kind="social_atomize", label="Atomize", config={"title": "Launch", "idempotency_key": "launch-2026-12"})
    s1 = asyncio.run(extra_nodes.execute_extra_node(node, "body", "", cfg, cbs, tmp_path))
    s2 = asyncio.run(extra_nodes.execute_extra_node(node, "body", "", cfg, cbs, tmp_path))
    assert s1[0] == "draft:Launch" and s2[0] == "draft:Launch" and "Replayed" in s2[1]
    assert calls == ["srv.post_msg", "soc:Launch"]
