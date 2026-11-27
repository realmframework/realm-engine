"""Regression tests for all 7 UX & Architecture upgrades (centering, Built-in specs, Provider cards, Decisions, TTS persistence, Live Voice, Check-In)."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from features.ui.app import app
from features.ui.workspace_surface_styles import WORKSPACE_SURFACE_STYLES_CSS


def test_seven_ux_upgrades_contracts_and_api(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_ENGINE_DATA_DIR", str(tmp_path))
    # 1. Enlarged pages centered cleanly (zero hard-left `0 auto` containers)
    assert "margin-inline: 0 auto" not in WORKSPACE_SURFACE_STYLES_CSS
    assert ".cfg-content-inner { max-inline-size: 56rem; width: 100%; margin-inline: auto; }" in WORKSPACE_SURFACE_STYLES_CSS

    with TestClient(app) as client:
        # 2. Built-in Private AI status exposes real model names & repos
        lai = client.get("/api/local-ai/status")
        assert lai.status_code == 200
        presets = lai.json().get("presets", [])
        assert any("Muse Glimmer 30B" in p.get("model_name", "") for p in presets)
        assert any("Qwen3.5 2B" in p.get("model_name", "") for p in presets)

        # 3-7. HTML markers & placement contracts
        html = client.get("/").text
        settings = html.split('<dialog id="settings-modal"', 1)[1].split("</dialog>", 1)[0]
        memory = html.split('<dialog id="memory-modal"', 1)[1].split("</dialog>", 1)[0]

        # 3. Dedicated per-provider cards & scoped models
        for marker in ('id="provider-detail-card"', 'id="provider-models-list"', "PROV_LOGOS", "renderProviderCardsGrid"):
            assert marker in html, f"Missing provider card marker: {marker}"

        # 4. Decision Models panel & API routes + Workflow Studio node
        for marker in ('id="decision-models-panel"', 'id="dec-providers-grid"', 'id="dec-typesafe-key"', 'decision: "wf_k_decision"'):
            assert marker in html, f"Missing decision model marker: {marker}"
        dec_st = client.get("/api/decisions/status")
        assert dec_st.status_code == 200
        assert {p["id"] for p in dec_st.json()["providers"]} == {"ollama", "typesafe", "openai", "gemini"}
        dec_cfg = client.post("/api/decisions/config", json={"provider": "typesafe", "model": "jev-latest"})
        assert dec_cfg.status_code == 200 and dec_cfg.json()["config"]["provider"] == "typesafe"

        # 5. TTS audio model & voice persistence
        assert "preferred_tts_model" in html and "preferred_tts_voice" in html

        # 6. Dedicated subtle Live Voice waveform button alongside permanent Send arrow & overlay dialog
        for marker in ('id="live-voice-modal"', 'id="lv-orb"', 'id="live-voice-btn"', 'id="cp-live-voice-btn"', "syncVoiceWaveButtons", "openLiveVoiceSession", "#decision-models-panel [hidden]"):
            assert marker in html, f"Missing live voice / hidden CSS marker: {marker}"
        assert "is-voice-wave-btn" not in html

        # 7. Automatic Check-In moved into Settings (NOT inside Memory modal), and My Profile is default tab
        assert 'id="mem-hb-enabled"' in settings and 'id="mem-hb-enabled"' not in memory
        assert 'id="mem-tab-person" type="button" role="tab" data-mem-tab="person" aria-selected="true"' in memory
