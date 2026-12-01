"""Integration tests for Social Studio Media Bin, Pillow RGBA Caption Overlays & Multi-Scene 9:16 ffmpeg Reels."""

from __future__ import annotations

import io
import struct
import wave
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import Image

from core.contracts import WorkspaceConfig
from features.social import media_ffmpeg, reel_overlays
from features.social import router as social_router


def _make_png() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (640, 480), (24, 92, 138)).save(buf, format="PNG")
    return buf.getvalue()


def _make_wav(seconds: float = 1.0) -> bytes:
    buf = io.BytesIO()
    sr = 8000
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(struct.pack("<" + "h" * int(sr * seconds), *([0] * int(sr * seconds))))
    return buf.getvalue()


def _client(tmp_path: Path) -> TestClient:
    app = FastAPI()
    cfg = WorkspaceConfig(knowledge_dir="kb", strict_local_only=True)
    app.include_router(social_router.build_router(lambda: tmp_path, lambda: cfg, None, None, None))
    return TestClient(app)


def test_media_bin_upload_security_overlays_and_multiscene_reel(tmp_path: Path) -> None:
    client = _client(tmp_path)
    post = client.post(
        "/api/social/posts",
        json={"title": "Local Reels Launch", "platform": "instagram_reel", "content": "Cut vertical reels locally without SaaS."},
    )
    assert post.status_code == 200
    post_id = post.json()["item"]["id"]

    # Reject unsupported file extension & invalid filename
    bad_up = client.post("/api/social/media/upload", files={"file": ("malware.exe", b"MZ", "application/octet-stream")})
    assert bad_up.status_code == 400
    assert client.get("/api/social/media/..%2Fsecret.png").status_code in {400, 404}

    # Upload real image + real audio track
    img_up = client.post("/api/social/media/upload", files={"file": ("hero.png", _make_png(), "image/png")})
    assert img_up.status_code == 200
    img_name = img_up.json()["asset"]["name"]
    assert img_up.json()["asset"]["kind"] == "image"

    aud_up = client.post("/api/social/media/upload", files={"file": ("track.wav", _make_wav(2.0), "audio/wav")})
    assert aud_up.status_code == 200
    aud_name = aud_up.json()["asset"]["name"]
    assert aud_up.json()["asset"]["kind"] == "audio"

    # Stream uploaded image back cleanly
    stream_r = client.get(f"/api/social/media/{img_name}")
    assert stream_r.status_code == 200 and stream_r.content.startswith(b"\x89PNG")

    # Pillow RGBA caption overlay & gradient card generators produce valid 1080x1920 PNGs
    cap_png = reel_overlays.render_caption_overlay_rgba("Ship 9:16 Reels offline", style="glass_pill", pos="bottom")
    card_png = reel_overlays.render_reel_card_png("Hook", "Zero cloud fees.", "REALM", theme="emerald")
    assert Image.open(io.BytesIO(cap_png)).size == (1080, 1920)
    assert Image.open(io.BytesIO(card_png)).size == (1080, 1920)

    # Multi-scene real ffmpeg render if ffmpeg is installed in environment
    if media_ffmpeg.detect_ffmpeg():
        rend = client.post(
            f"/api/social/posts/{post_id}/render-reel",
            json={
                "approved": True,
                "audio_file": aud_name,
                "audio_volume": 0.9,
                "burn_captions": True,
                "caption_style": "glass_pill",
                "caption_pos": "bottom",
                "fps": 24,
                "scenes": [
                    {"caption": "Scene 1 Image", "media_file": img_name, "duration": 1.0, "theme": "obsidian"},
                    {"caption": "Scene 2 Card", "spoken_line": "Pure local ffmpeg pipeline.", "duration": 1.0, "theme": "sunset"},
                ],
            },
        )
        assert rend.status_code == 200, rend.text
        url = rend.json()["url"]
        mp4_r = client.get(url)
        assert mp4_r.status_code == 200 and b"ftyp" in mp4_r.content[:32]

    # Clean delete from Media Bin
    assert client.delete(f"/api/social/media/{img_name}").status_code == 200
    assert client.get(f"/api/social/media/{img_name}").status_code == 404
