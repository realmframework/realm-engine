"""Adversarial regression tests verifying FFmpeg Reels enforces -protocol_whitelist file on all inputs."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from core import social_contracts as sc
from features.social import media_assets, media_ffmpeg


def test_reels_ffmpeg_whitelists_protocols_and_demuxers_for_all_inputs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    area = "knowledge_base"
    mdir = media_assets.media_dir(tmp_path, area)
    img = mdir / "slide.jpg"
    vid = mdir / "clip.mp4"
    aud = mdir / "track.mp3"
    img.write_bytes(b"\xff\xd8\xff\xd9")
    vid.write_bytes(b"ftypmp42")
    aud.write_bytes(b"ID3")

    commands: list[list[str]] = []

    def fake_run(argv: list[str], **_kw: object) -> subprocess.CompletedProcess[str]:
        commands.append(list(argv))
        Path(argv[-1]).write_bytes(b"fake-mp4")
        return subprocess.CompletedProcess(argv, 0, "", "")

    monkeypatch.setattr(media_ffmpeg, "detect_ffmpeg", lambda: "/usr/bin/ffmpeg")
    monkeypatch.setattr(media_ffmpeg, "run_utf8", fake_run)
    monkeypatch.setattr(media_assets, "has_audio_stream", lambda _p: False)

    req = sc.RenderReelRequest(
        title="Test Reel",
        approved=True,
        burn_captions=True,
        audio_file="track.mp3",
        scenes=[
            sc.ReelSceneSpec(caption="Video scene", media_file="clip.mp4", duration=2.0),
            sc.ReelSceneSpec(caption="Image scene", media_file="slide.jpg", duration=2.0),
            sc.ReelSceneSpec(caption="Title card", spoken_line="Body", duration=2.0),
        ],
    )
    out = tmp_path / "reel.mp4"
    res = media_ffmpeg.render_slides_reel_mp4(tmp_path, area, None, out, accent_hex="#4BB8E8", glow_hex="#38D399", brand_name="REALM", req=req)
    assert res["needs_approval"] is False and out.is_file() and len(commands) == 4

    for cmd in commands:
        for idx, tok in enumerate(cmd):
            if tok != "-i":
                continue
            src = cmd[idx + 1]
            if src.startswith("anullsrc"):
                continue
            window = cmd[max(0, idx - 6) : idx]
            assert "-protocol_whitelist" in window and "file" in window, f"Missing protocol whitelist before -i {src}: {cmd}"
            assert "-f" in window, f"Missing explicit demuxer before -i {src}: {cmd}"
            if src.endswith(".mp4"):
                assert "-enable_drefs" in window and "0" in window
