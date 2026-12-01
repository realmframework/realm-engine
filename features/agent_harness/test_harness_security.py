"""Security invariants for agent-selected and automatic verification."""

import asyncio
from pathlib import Path
from typing import Any

import pytest

from core import contracts
from core import harness_contracts as hc
from features.agent_harness import engine, tools_exec


def test_auto_verify_requires_the_same_approval_as_a_requested_verifier(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "package.json").write_text('{"scripts":{"test":"fixture"}}')
    executed: list[list[str]] = []
    def verifier(argv: list[str], *_args: object, **_kwargs: object) -> tuple[bool, str]:
        executed.append(argv)
        return True, "fixture"
    monkeypatch.setattr(tools_exec, "_run_argv", verifier)
    assert not tools_exec.tool_run_verification(tmp_path, "npm_test")[0]

    async def run(approved: bool) -> bool:
        calls = 0
        async def model(*_args: Any, **_kwargs: Any) -> dict[str, object]:
            nonlocal calls
            calls += 1
            if calls == 1:
                return {"tool_calls": [{"id": "write", "name": "write_file", "arguments": {"path": "fixture.txt", "content": "fixture"}}]}
            return {"text": "Complete", "tool_calls": []}
        req = hc.HarnessRunRequest(goal="Write a harmless fixture.", auto_verify=True, max_steps=5)
        cfg = contracts.WorkspaceConfig(knowledge_dir="fixture")
        saw_approval = False
        async for event in engine.run_harness_stream(req, tmp_path, "fixture", tmp_path, cfg, contracts.TutorConfig(), model, {}):
            if event["event"] == "approval_required":
                assert event["name"] == "run_verification"
                saw_approval = True
                if approved:
                    assert not engine.resolve_approval(str(event["run_id"]), True)
                assert engine.resolve_approval(
                    str(event["run_id"]), approved, call_id=str(event["call_id"]), token=str(event["token"]), area="fixture"
                )
        return saw_approval

    assert asyncio.run(run(False)) and not executed
    assert asyncio.run(run(True)) and executed == [["npm", "test", "--", "--watchAll=false"]]
