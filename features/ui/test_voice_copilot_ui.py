"""Regression tests for Copy Buttons, Copilot Autonomy Tier Switcher & Fast Voice Control UI."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from features.ui.app import app


def test_copy_tier_and_voice_control_markers_in_html(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_ENGINE_DATA_DIR", str(tmp_path))
    with TestClient(app) as client:
        html = client.get("/").text
        # 1. Copy buttons on Main Chat user messages & Copilot user + AI messages
        for marker in (
            "chat-user-row",
            "data-copy-user",
            "cpCopyBtnHtml",
            "cpBindCopyButtons",
            "cp-msg-user-wrap",
            "cp-msg-actions",
        ):
            assert marker in html, f"Missing copy marker: {marker}"

        # 2. Copilot Autonomy Tier selector & auto-apply permitted actions
        for marker in (
            'id="cp-tier-badge"',
            'id="cp-tier-select"',
            "setCopilotAutonomyTier",
            "loadCopilotAutonomyTier",
            "act.needs_approval === false",
        ):
            assert marker in html, f"Missing Copilot tier marker: {marker}"

        # 3. Fast cross-platform voice control & Copilot mic + auto-send toggle
        for marker in (
            'id="cp-mic-btn"',
            'id="voice-autosend-toggle"',
            "toggleVoiceCapture",
            "attachVoiceVad",
            "speakVoiceReply",
            "handleCopilotVoiceLoopAfterAnswer",
            "VOICE_STOP_RE",
        ):
            assert marker in html, f"Missing voice control marker: {marker}"

        # 4. Copilot Autonomy Tier PATCH roundtrip via real /api/autonomy/patch route
        patch_res = client.post(
            "/api/autonomy/patch",
            json={
                "scope": "agent:saga",
                "new_ceiling": "tier_1_2",
                "evidence": "Player adjusted Copilot autonomy tier from Copilot Options",
                "note": "Switched in Copilot Options",
            },
        )
        assert patch_res.status_code == 200
        aut = patch_res.json().get("autonomy", {})
        assert aut.get("agent_ceilings", {}).get("saga") == "tier_1_2"
