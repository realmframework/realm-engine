"""Regression tests for redesigned Programming Studio Command Center & Social Carousel/Reels Studio UI."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from features.ui import app as ui_app


def test_programming_command_center_and_social_reels_editor_ui(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("REALM_MODE", raising=False)
    monkeypatch.setattr(ui_app.workspace, "REPO_ROOT", tmp_path)
    client = TestClient(ui_app._build_local_app())
    html = client.get("/").text

    # Programming Studio defaults to Test & Lint Runner Command Center + bridges to native Source Control & Copilot
    prog = html.split('<dialog id="prog-modal"', 1)[1].split("</dialog>", 1)[0]
    assert 'id="pr-tab-runner" type="button" role="tab" data-pr-tab="runner" aria-selected="true"' in prog
    for marker in (
        'id="pr-kpi-branch"',
        'id="pr-run-all-btn"',
        'id="pr-open-git-sidebar-btn"',
        'id="pr-fix-copilot-btn"',
        'id="pr-dec-search"',
        'id="pr-send-spec-copilot"',
    ):
        assert marker in prog, f"Missing Programming Command Center marker: {marker}"

    # Social Studio splits into dedicated Carousel Designer & Multi-Track 9:16 Reels Video Editor
    social = html.split('<dialog id="social-modal"', 1)[1].split("</dialog>", 1)[0]
    for marker in (
        'id="soc-tab-media"',
        'id="soc-tab-reels"',
        'id="car-canvas"',
        'id="car-add-slide-btn"',
        'id="car-save-slides-btn"',
        'id="reel-viewport"',
        'id="reel-play-btn"',
        'id="reel-import-btn"',
        'id="reel-vo-gen-btn"',
        'id="reel-track-scenes"',
        'id="reel-track-caps"',
        'id="reel-track-audio"',
        'id="soc-exp-reel-btn"',
    ):
        assert marker in social, f"Missing Social Carousel / Reels marker: {marker}"
