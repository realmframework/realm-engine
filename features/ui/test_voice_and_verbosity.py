"""Tests for typed-chat auto-speech guard, two-mode futuristic Live Voice UI, and 4-step per-agent verbosity."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from core import agent_personas, persona_codec
from core.agent_presets import BUILTIN_AGENT_MAP
from features.ui import workspace
from features.ui.app import app


def test_verbosity_codec_roundtrip_and_prompt_injection() -> None:
    saga = BUILTIN_AGENT_MAP["saga"]
    assert saga.verbosity == "raw"
    assert "Response Length" not in persona_codec.build_persona_prompt(saga)

    for step, marker in (
        ("brief", "SHORTEST"),
        ("concise", "CONCRETE"),
        ("detailed", "DEEP"),
    ):
        updated = saga.model_copy(update={"verbosity": step})
        md = persona_codec.render_persona_md(updated)
        assert f"verbosity: {step}" in md
        parsed = persona_codec.parse_persona_md(md, "saga")
        assert parsed is not None
        assert parsed.verbosity == step
        assert parsed.customized is True
        prompt = persona_codec.build_persona_prompt(parsed)
        assert marker in prompt

    raw_parsed = persona_codec.parse_persona_md(persona_codec.render_persona_md(saga), "saga")
    assert raw_parsed is not None
    assert raw_parsed.verbosity == "raw"
    assert raw_parsed.customized is False


def test_agent_verbosity_patch_and_save_persistence(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(workspace, "REPO_ROOT", tmp_path)
    agent_personas.seed_default_agents(tmp_path)

    with TestClient(app) as client:
        res = client.patch("/api/agents/saga/verbosity", json={"verbosity": "brief"})
        assert res.status_code == 200
        payload = res.json()
        assert payload["agent"]["verbosity"] == "brief"
        assert "verbosity: brief" in payload["agent"]["raw_markdown"]

        reloaded = agent_personas.get_agent(tmp_path, "saga")
        assert reloaded.verbosity == "brief"
        assert "SHORTEST" in persona_codec.build_persona_prompt(reloaded)

        res_missing = client.patch("/api/agents/nonexistent_agent_xyz/verbosity", json={"verbosity": "concise"})
        assert res_missing.status_code == 404

        create_res = client.post(
            "/api/agents",
            json={
                "name": "Terse Bot",
                "role": "Quick Reviewer",
                "verbosity": "concise",
                "instructions": "Be factual.",
            },
        )
        assert create_res.status_code == 200
        assert create_res.json()["agent"]["verbosity"] == "concise"


def test_voice_guard_live_voice_stages_and_verbosity_ui_contracts() -> None:
    with TestClient(app) as client:
        html = client.get("/").text

        # 1. Typed messages never unexpectedly auto-speak
        for marker in ("consumeVoicePromptFlag", "lastMainPromptWasVoice", "lastCopilotPromptWasVoice", "pendingVoiceSendTarget"):
            assert marker in html, f"Missing auto-speech guard marker: {marker}"

        # 2. Futuristic Main Chat Live Voice Stage + Non-Blocking Copilot Inline Plasma Orb Dock
        for marker in (
            'id="live-voice-stage"',
            'id="lv-stage-canvas"',
            'id="lv-stage-orb"',
            'id="lv-stage-motion-btn"',
            'id="lv-stage-speaker-btn"',
            'id="lv-stage-mic-btn"',
            'id="lv-stage-end-btn"',
            'id="cp-live-voice-bar"',
            'id="cp-lv-orb"',
            'id="cp-lv-speaker-btn"',
            'id="cp-lv-mic-btn"',
            'id="cp-lv-end-btn"',
            "@media (prefers-reduced-motion: no-preference)",
        ):
            assert marker in html, f"Missing Live Voice UI marker: {marker}"

        # Sacred Prompt Pill guardrail: Copilot inline orb bar lives ONLY in Copilot, never inside #search-dock
        search_dock = html.split('id="search-dock"', 1)[1].split("</search>", 1)[0]
        assert "cp-live-voice-bar" not in search_dock
        assert "verb-seg" not in search_dock

        # 3. 4-step Verbosity UI hooks in Agent Studio Editor, Roster & Copilot Options
        for marker in (
            'id="agent-ed-verbosity-group"',
            'id="cp-verb-group"',
            "AGENT_VERBOSITY_STEPS",
            "patchAgentVerbosity",
            "agentVerbosityRowHtml",
        ):
            assert marker in html, f"Missing verbosity UI marker: {marker}"
