"""Vertical-slice tests for Social, Media & Reels Studio (Atomizer, Hunter Lint, PDF/PNG/SRT/ZIP, ffmpeg)."""

from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core.contracts import WorkspaceConfig
from features.social import atomizer, media_ffmpeg
from features.social import router as social_router


def _client(tmp_path: Path, pushed: list[str] | None = None) -> TestClient:
    app = FastAPI()
    cfg = WorkspaceConfig(knowledge_dir="kb", strict_local_only=True)
    app.include_router(
        social_router.build_router(
            lambda: tmp_path,
            lambda: cfg,
            None,
            lambda doc_id: f"Local-first architecture guide ({doc_id}): zero telemetry, fast hybrid search, and clear milestones.",
            lambda _area, text, _proj: (pushed.append(text) if pushed is not None else None) or 1,
        )
    )
    return TestClient(app)


def test_brand_voice_atomize_hunter_lint_and_crud(tmp_path: Path) -> None:
    pushed: list[str] = []
    client = _client(tmp_path, pushed)

    bv = client.put(
        "/api/social/brand-voice",
        json={"brand_name": "REALM Labs", "audience": "Solo builders", "tone": "direct and clear", "content_pillars": ["Local AI"], "banned_cliches": ["game-changer", "delve"], "default_cta": "Try it locally."},
    )
    assert bv.status_code == 200 and bv.json()["brand_voice"]["brand_name"] == "REALM Labs"

    # Atomize from Codex document ID (offline deterministic fallback)
    at = client.post("/api/social/atomize", json={"source_doc_id": "guide-1", "platforms": ["linkedin", "x_thread", "instagram_reel"], "title": "Local-First AI"})
    assert at.status_code == 200
    created = at.json()["created"]
    assert len(created) == 3 and all(p["hook_score"] >= 50 for p in created)
    li = next(p for p in created if p["platform"] == "linkedin")
    assert len(li["carousel_slides"]) >= 3

    # Hunter Hook Linter catches clichés and long X posts
    bad_score, bad_notes = atomizer.lint_social_post("In today's fast-paced world, let's delve into this game-changer " + ("word " * 70), "x_thread", atomizer.sc.BrandVoice())
    assert bad_score < 60 and any("cliché" in n.lower() for n in bad_notes) and any("280" in n for n in bad_notes)

    # Calendar patch + Push to Work Board
    patched = client.patch(f"/api/social/posts/{li['id']}", json={"status": "scheduled", "scheduled_date": "2026-12-01"})
    assert patched.status_code == 200 and patched.json()["item"]["status"] == "scheduled"
    pw = client.post(f"/api/social/posts/{li['id']}/push-work")
    assert pw.status_code == 200 and pw.json()["added"] == 1 and len(pushed) == 1

    # Delete
    assert client.delete(f"/api/social/posts/{li['id']}").status_code == 200
    assert client.delete(f"/api/social/posts/{li['id']}").status_code == 404


def test_local_media_exports_carousel_png_srt_zip_and_ffmpeg_gate(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    client = _client(tmp_path)
    res = client.post("/api/social/atomize", json={"source_text": "Why local-first AI beats cloud subscriptions for solo creators.", "platforms": ["linkedin", "instagram_reel"]})
    post_id = res.json()["created"][0]["id"]

    pdf_r = client.post(f"/api/social/posts/{post_id}/export-carousel")
    assert pdf_r.status_code == 200
    pdf_file = tmp_path / "kb" / pdf_r.json()["path"]
    assert pdf_file.exists() and pdf_file.read_bytes().startswith(b"%PDF")

    png_r = client.post(f"/api/social/posts/{post_id}/export-graphic", json={"format_preset": "thumb_16x9", "dark_style": False})
    assert png_r.status_code == 200
    png_file = tmp_path / "kb" / png_r.json()["path"]
    assert png_file.exists() and png_file.read_bytes().startswith(b"\x89PNG")

    srt_r = client.post(f"/api/social/posts/{post_id}/export-srt")
    assert srt_r.status_code == 200 and "00:00:00,000 -->" in srt_r.json()["srt"]

    pack_r = client.get(f"/api/social/posts/{post_id}/export-pack")
    assert pack_r.status_code == 200
    with zipfile.ZipFile(io.BytesIO(pack_r.content)) as zf:
        names = set(zf.namelist())
        assert {"post-copy.txt", "captions.srt", "carousel-4x5.pdf", "quote-card.png"}.issubset(names)

    # ffmpeg Tier 2 approval gate (when global ceiling is Tier 1) + safe path traversal guard
    from core import autonomy

    monkeypatch.setattr(media_ffmpeg, "detect_ffmpeg", lambda: "/usr/local/bin/ffmpeg")
    autonomy.apply_autonomy_patch(tmp_path, scope="workspace", new_ceiling="tier_1_only")
    gate_r = client.post(f"/api/social/posts/{post_id}/render-reel", json={"seconds_per_slide": 4, "approved": False})
    assert gate_r.status_code == 202 and gate_r.json()["needs_approval"] is True

    bad_audio = client.post(f"/api/social/posts/{post_id}/render-reel", json={"audio_rel_path": "../../etc/passwd", "approved": True})
    assert bad_audio.status_code == 400

    # Organization policy disable returns 403
    (tmp_path / "policy.json").write_text(json.dumps({"disabled_modules": ["social_studio"]}), encoding="utf-8")
    assert client.get("/api/social").status_code == 403
