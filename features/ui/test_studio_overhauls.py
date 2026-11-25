"""Regression tests for redesigned Programming Studio Command Center & Social Carousel/Reels Studio UI + Full Middleware MP4 Upload."""

from __future__ import annotations

import io
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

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
        'id="pr-kpi-branch"', 'id="pr-run-all-btn"', 'id="pr-open-git-sidebar-btn"',
        'id="pr-fix-copilot-btn"', 'id="pr-dec-search"', 'id="pr-send-spec-copilot"',
    ):
        assert marker in prog, f"Missing Programming Command Center marker: {marker}"

    # Social Studio splits into dedicated Carousel Designer & Full-Bleed Pro NLE Reels Video Editor (zero fake marketing placeholder text)
    social = html.split('<dialog id="social-modal"', 1)[1].split("</dialog>", 1)[0]
    assert "Grab attention in 2 seconds" not in html
    for marker in (
        'id="soc-tab-media"', 'id="soc-tab-reels"', 'id="car-canvas"', 'id="car-add-slide-btn"',
        'id="car-save-slides-btn"', 'id="reel-viewport"', 'id="reel-empty-stage"', 'id="reel-play-btn"',
        'id="reel-import-btn"', 'id="reel-vo-gen-btn"', 'id="reel-track-scenes"', 'id="reel-track-caps"',
        'id="reel-track-audio"', 'id="reel-ruler"', 'id="reel-aspect-seg"', 'id="soc-exp-reel-btn"',
    ):
        assert marker in social, f"Missing Social Carousel / Reels marker: {marker}"

    # Full-middleware integration check: multipart upload + standalone Reel render MUST NOT be rejected by http_guard / upload_guard!
    buf = io.BytesIO()
    Image.new("RGB", (1280, 720), (30, 80, 140)).save(buf, format="PNG")
    up = client.post("/api/social/media/upload", files={"file": ("clip-frame.png", buf.getvalue(), "image/png")})
    assert up.status_code == 200, up.text
    asset_name = up.json()["asset"]["name"]
    assert client.get(f"/api/social/media/{asset_name}").status_code == 200

    if shutil.which("ffmpeg"):
        rend = client.post(
            "/api/social/reels/render",
            json={
                "title": "Direct Clip Test",
                "aspect_ratio": "9:16",
                "approved": True,
                "fps": 24,
                "scenes": [{"media_file": asset_name, "duration": 1.0, "fit_mode": "blur_fit", "color_filter": "cinematic"}],
            },
        )
        assert rend.status_code == 200, rend.text
        assert client.get(rend.json()["url"]).status_code == 200
