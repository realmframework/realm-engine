"""Tests for Local Offline Whisper STT, Image OCR, Scanned PDF rescue & Audio-to-Markdown conversion."""

from __future__ import annotations

import io
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

from core import local_stt
from features.ingestion import converters, vision_ocr


def _png_bytes(label: str = "REALM RECEIPT 42.50 EUR") -> bytes:
    img = Image.new("RGB", (480, 140), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.text((24, 52), label, fill=(10, 10, 10))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_local_stt_detection_and_audio_markdown_fallback(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(local_stt.shutil, "which", lambda _name: None)
    info = local_stt.detect_local_stt(tmp_path)
    assert info["available"] is False and info["engine"] == "none" and info["install_hint"]

    md = converters.convert_bytes_to_markdown("meeting_memo.mp3", b"ID3fakeaudio")
    assert "Audio Imported (Local Whisper Needed)" in md and "transcript" in md

    monkeypatch.setattr(local_stt, "transcribe_audio_bytes", lambda *_a, **_kw: ("Decided to launch on Monday.", "whisper-cpp"))
    md_ok = converters.convert_bytes_to_markdown("standup.wav", b"RIFFfake")
    assert "Transcript (whisper-cpp)" in md_ok and "Decided to launch on Monday." in md_ok


def test_image_ocr_conversion_and_vision_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    png = _png_bytes()
    monkeypatch.setattr(vision_ocr, "ocr_image_bytes", lambda _b: ("Coffee Shop\nTotal: 14.50 EUR", "macos-vision"))
    monkeypatch.setattr(vision_ocr, "describe_with_local_vision", lambda _b: "Photo of a paper receipt.")
    md = converters.convert_bytes_to_markdown("coffee_receipt.png", png)
    assert "Extracted Text (macos-vision)" in md and "14.50 EUR" in md and "Visual Description (Local Vision)" in md
