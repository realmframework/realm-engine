"""Unit tests for HTTP 429 backoff parsing, gliding browser FX, macOS Speech & fast Whisper STT."""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest

from core import browser_fx, local_stt, local_tts, macos_speech, tool_payloads


def test_retry_delay_for_status_honors_header_and_body_hints() -> None:
    r_hdr = httpx.Response(429, headers={"Retry-After": "4"}, text="rate limited")
    assert tool_payloads.retry_delay_for_status(r_hdr, 0) == pytest.approx(4.4, abs=0.05)

    r_json = httpx.Response(429, json={"error": {"message": "request reached organization max RPM: 3, please try again after 2 seconds"}})
    assert tool_payloads.retry_delay_for_status(r_json, 0) == pytest.approx(2.5, abs=0.05)

    r_text = httpx.Response(429, text="please try again after 3 seconds")
    assert tool_payloads.retry_delay_for_status(r_text, 0) == pytest.approx(3.5, abs=0.05)

    r_exp = httpx.Response(503, text="temporarily unavailable")
    assert tool_payloads.retry_delay_for_status(r_exp, 0) == pytest.approx(2.2, abs=0.05)
    assert tool_payloads.retry_delay_for_status(r_exp, 1) == pytest.approx(4.4, abs=0.05)
    capped = tool_payloads.retry_delay_for_status(httpx.Response(429, headers={"Retry-After": "99"}), 0)
    assert capped is not None and capped <= 15.0


def test_browser_fx_overlay_glides_between_coordinates_with_trail() -> None:
    js = browser_fx.build_agent_overlay_js(action="click", x=420, y=310, from_x=80, from_y=90, label="Click result")
    assert "fx=80,fy=90" in js
    assert "requestAnimationFrame" in js
    assert "__ra_trail" in js and "cubic-bezier" in js

    js_read = browser_fx.build_agent_overlay_js(action="read", x=0, y=0, from_x=100, from_y=120, label="Reading page")
    assert "input[type=search]" in js_read and "__ra_scan" in js_read


def test_local_tts_synthesizes_or_handles_empty() -> None:
    assert local_tts.synthesize_wav("   ") == b""
    if local_tts.is_available():
        wav = local_tts.synthesize_wav("Hello", language="en")
        assert wav.startswith(b"RIFF") and len(wav) > 200


def test_local_stt_prefers_apple_speech_and_uses_fast_whisper_base(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(local_stt.shutil, "which", lambda name: "/usr/bin/whisper" if name == "whisper" else None)
    monkeypatch.setattr(macos_speech, "is_available", lambda: True)
    info = local_stt.detect_local_stt(tmp_path)
    assert info["available"] is True and info["engine"] == "apple-speech"

    monkeypatch.setattr(macos_speech, "transcribe_file", lambda _p, language="en": f"hello ({language})")
    txt, eng = local_stt.transcribe_audio_bytes(b"RIFFdata", filename="clip.wav", language="en", base=tmp_path)
    assert txt == "hello (en)" and eng == "apple-speech"

    # When Apple Speech returns empty (e.g. denied permission), falls back to whisper --model base --fp16 False.
    captured: list[list[str]] = []

    def _fake_run(cmd: list[str], **_kw: object) -> None:
        captured.append(list(cmd))
        out_dir = Path(cmd[cmd.index("--output_dir") + 1])
        src_stem = Path(cmd[1]).stem
        (out_dir / f"{src_stem}.txt").write_text("fallback ok\n", encoding="utf-8")

    monkeypatch.setattr(macos_speech, "transcribe_file", lambda _p, language="en": "")
    monkeypatch.setattr(local_stt, "run_utf8", _fake_run)
    txt2, eng2 = local_stt.transcribe_audio_bytes(b"RIFF\x24\x00\x00\x00WAVE", filename="clip.wav", language="de", base=tmp_path)
    assert txt2 == "fallback ok" and eng2 == "whisper-cli"
    assert captured and "--model" in captured[0] and "base" in captured[0] and "--fp16" in captured[0] and "False" in captured[0]


def test_macos_speech_safe_without_bundle_or_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(macos_speech, "_has_usage_description", lambda: False)
    assert macos_speech.is_available() is False
    assert macos_speech.transcribe_file(tmp_path / "missing.wav") == ""
