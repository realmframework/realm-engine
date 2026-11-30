"""Multi-provider Agent Harness & Subagent regression tests (Gemini, Kimi, DeepSeek, Mistral, Responses, Local)."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

import pytest

from core import contracts
from core import harness_contracts as hc
from features.agent_harness import engine, subagents


@pytest.mark.parametrize(("provider", "model"), [
    ("gemini", "gemini-4-neon"),
    ("kimi", "kimi-k3.1-pro"),
    ("deepseek", "deepseek-v4-pro"),
    ("mistral", "mistral-large-4"),
    ("openai", "gpt-6.2-astra"),
    ("xai", "grok-4.7"),
])
def test_harness_and_subagent_preserve_provider_tool_state(tmp_path: Path, provider: str, model: str) -> None:
    ws = tmp_path / "proj"
    ws.mkdir()
    (ws / "app.py").write_text("VALUE = 42\n", encoding="utf-8")
    seen_msgs: list[list[dict[str, Any]]] = []
    responses_items = [
        {"type": "reasoning", "id": "rs_1", "summary": [], "encrypted_content": "enc_1"},
        {"type": "function_call", "id": "fc_1", "call_id": "call12345", "name": "read_file", "arguments": '{"path":"app.py"}'},
    ]

    async def fake_llm(messages: list[dict[str, Any]], _tools: list[dict[str, Any]], _cfg: contracts.TutorConfig, **_kw: Any) -> dict[str, Any]:
        seen_msgs.append([dict(m) for m in messages])
        if len(seen_msgs) == 1:
            call: dict[str, Any] = {"id": "call12345", "name": "read_file", "arguments": {"path": "app.py"}, "raw_arguments": '{"path":"app.py"}'}
            if provider == "gemini":
                call["gemini_thought_signature"] = "sig-gemini-42"
            res: dict[str, Any] = {"text": "", "thinking": "Inspecting app.py", "tool_calls": [call], "usage": {}}
            if provider == "mistral":
                res["assistant_content"] = [{"type": "thinking", "thinking": [{"type": "text", "text": "Inspecting"}]}]
            if provider in {"openai", "xai"}:
                res["responses_items"] = responses_items
            return res
        return {"text": "VALUE is 42.", "thinking": "", "tool_calls": [], "usage": {}}

    cfg = contracts.WorkspaceConfig(knowledge_dir="proj", strict_local_only=False)
    t_cfg = contracts.TutorConfig(provider=provider, model=model, api_key="fixture")  # type: ignore[arg-type]
    req = hc.HarnessRunRequest(
        goal="Read app.py", auto_verify=False, max_steps=4,
        history=[hc.HarnessHistoryTurn(role="user", content="Earlier Q"), hc.HarnessHistoryTurn(role="assistant", content="Earlier A")],
    )

    async def _run() -> list[dict[str, object]]:
        return [ev async for ev in engine.run_harness_stream(req, tmp_path, "proj", ws, cfg, t_cfg, fake_llm, {})]

    events = asyncio.run(_run())
    assert any(e.get("event") == "run_done" and e.get("status") == "completed" for e in events)
    assert len(seen_msgs) == 2
    step2 = seen_msgs[1]
    assistant_msg, tool_msg = step2[-2], step2[-1]
    assert tool_msg["role"] == "tool" and tool_msg["name"] == "read_file" and tool_msg["tool_call_id"] == "call12345"
    if provider in {"openai", "xai"}:
        assert assistant_msg.get("responses_items") == responses_items
    elif provider == "gemini":
        assert assistant_msg["tool_calls"][0]["extra_content"] == {"google": {"thought_signature": "sig-gemini-42"}}
    elif provider in {"kimi", "deepseek"}:
        assert assistant_msg["reasoning_content"] == "Inspecting app.py"
        assert any("<earlier_chat>" in str(m.get("content") or "") for m in step2)
    elif provider == "mistral":
        assert assistant_msg["content"] == [{"type": "thinking", "thinking": [{"type": "text", "text": "Inspecting"}]}]

    # Verify isolated subagent ALSO emits valid JSON arguments & preserves tool_msg["name"] + signatures
    sub_seen: list[list[dict[str, Any]]] = []

    async def sub_llm(messages: list[dict[str, Any]], _tools: list[dict[str, Any]], _cfg: contracts.TutorConfig, **_kw: Any) -> dict[str, Any]:
        sub_seen.append([dict(m) for m in messages])
        if len(sub_seen) == 1:
            call: dict[str, Any] = {"id": "sub123456", "name": "read_file", "arguments": {"path": "app.py"}}
            if provider == "gemini":
                call["gemini_thought_signature"] = "sub-sig"
            return {"text": "", "thinking": "sub-think", "tool_calls": [call], "usage": {}}
        return {"text": "Subagent found VALUE=42.", "thinking": "", "tool_calls": [], "usage": {}}

    report = asyncio.run(subagents.run_isolated_subagent(
        root=tmp_path, area="proj", workspace_dir=ws, role="research", prompt="Check app.py",
        agent_id="wasp", cfg=cfg, primary_cfg=t_cfg, call_tools=sub_llm, callbacks={},
    ))
    assert "VALUE=42" in report and len(sub_seen) == 2
    sub_assistant, sub_tool = sub_seen[1][-2], sub_seen[1][-1]
    assert sub_tool["name"] == "read_file" and sub_tool["tool_call_id"] == "sub123456"
    parsed_args = json.loads(sub_assistant["tool_calls"][0]["function"]["arguments"])
    assert parsed_args == {"path": "app.py"}
    if provider == "gemini":
        assert sub_assistant["tool_calls"][0]["extra_content"] == {"google": {"thought_signature": "sub-sig"}}


def test_harness_local_tools_unsupported_falls_back_but_cloud_refuses(tmp_path: Path) -> None:
    ws = tmp_path / "proj"
    ws.mkdir()
    (ws / "note.txt").write_text("hello\n", encoding="utf-8")

    # Local Ollama model lacking native tools falls back to text tool mode cleanly
    local_flags: list[bool] = []

    async def local_llm(_m: list[dict[str, Any]], tools: list[dict[str, Any]], _c: contracts.TutorConfig, **kw: Any) -> dict[str, Any]:
        local_flags.append(bool(kw.get("allow_text_tool_calls", False)))
        if len(local_flags) == 1:
            assert tools
            return {"tools_unsupported": True}
        if len(local_flags) == 2:
            assert not tools
            return {"text": "", "tool_calls": [{"id": "loc123456", "name": "read_file", "arguments": {"path": "note.txt"}}], "usage": {}}
        return {"text": "Read hello.", "tool_calls": [], "usage": {}}

    cfg = contracts.WorkspaceConfig(knowledge_dir="proj", strict_local_only=False)
    evs = asyncio.run(_collect_harness(ws, tmp_path, cfg, contracts.TutorConfig(provider="ollama", model="gemma2:9b"), local_llm))
    assert local_flags == [False, True, True]
    assert any(e.get("event") == "run_done" and e.get("answer") == "Read hello." for e in evs)

    # Cloud provider MUST NEVER fall back to allow_text_tool_calls=True
    cloud_flags: list[bool] = []

    async def cloud_llm(_m: list[dict[str, Any]], _t: list[dict[str, Any]], _c: contracts.TutorConfig, **kw: Any) -> dict[str, Any]:
        cloud_flags.append(bool(kw.get("allow_text_tool_calls", False)))
        return {"tools_unsupported": True}

    asyncio.run(_collect_harness(ws, tmp_path, cfg, contracts.TutorConfig(provider="openai", model="gpt-4.1", api_key="k"), cloud_llm))
    assert cloud_flags == [False]


async def _collect_harness(
    ws: Path, root: Path, cfg: contracts.WorkspaceConfig, t_cfg: contracts.TutorConfig, llm: Any,
) -> list[dict[str, object]]:
    req = hc.HarnessRunRequest(goal="Read note.txt", auto_verify=False, max_steps=3)
    return [ev async for ev in engine.run_harness_stream(req, root, "proj", ws, cfg, t_cfg, llm, {})]
