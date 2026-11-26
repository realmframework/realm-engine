"""Zero-bloat offline Speech-to-Text (whisper-cpp / mlx_whisper / Apple Speech / whisper CLI)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from core import macos_speech
from core.media_inputs import local_media_options
from core.runtime import data_root
from core.subprocess_utils import hidden_popen_kwargs, run_utf8

_STT_TIMEOUT = 60
_AUDIO_EXTS = frozenset({".wav", ".mp3", ".m4a", ".mp4", ".ogg", ".webm", ".flac"})
_APPLE_NATIVE_EXTS = frozenset({".wav", ".mp3", ".m4a", ".mp4", ".flac"})


def _whisper_model_name() -> str:
    return os.environ.get("REALM_WHISPER_MODEL", "").strip() or "base"


def _find_whisper_cpp_model(base: Path) -> Path | None:
    search_dirs = [
        base / "models" / "whisper",
        Path.home() / ".cache" / "whisper",
        Path("/opt/homebrew/share/whisper-cpp"),
        Path("/usr/local/share/whisper-cpp"),
    ]
    for d in search_dirs:
        if d.is_dir() and not d.is_symlink():
            for cand in sorted(d.glob("ggml-*.bin")):
                if cand.is_file() and not cand.is_symlink():
                    return cand
    return None


def _install_hint() -> str:
    if sys.platform == "darwin":
        return "brew install whisper-cpp  # or: pipx install openai-whisper"
    if sys.platform == "win32":
        return "winget install Gyan.FFmpeg && pipx install openai-whisper"
    return "pipx install openai-whisper  # or install whisper-cpp"


def detect_local_stt(base: Path | None = None) -> dict[str, object]:
    """Detect the fastest available local offline Speech-to-Text engine."""
    root = base or data_root()
    wcpp = shutil.which("whisper-cli") or shutil.which("whisper-cpp")
    wmodel = _find_whisper_cpp_model(root) if wcpp else None
    if wcpp and wmodel:
        return {"available": True, "engine": "whisper-cpp", "binary": wcpp, "model_path": str(wmodel), "install_hint": _install_hint()}
    if mlx := shutil.which("mlx_whisper"):
        return {"available": True, "engine": "mlx-whisper", "binary": mlx, "model_path": "", "install_hint": _install_hint()}
    if macos_speech.is_available():
        return {"available": True, "engine": "apple-speech", "binary": "Speech.framework", "model_path": "on-device", "install_hint": _install_hint()}
    if cli := shutil.which("whisper"):
        return {"available": True, "engine": "whisper-cli", "binary": cli, "model_path": _whisper_model_name(), "install_hint": _install_hint()}
    return {"available": False, "engine": "none", "binary": "", "model_path": "", "install_hint": _install_hint()}


def _to_wav_if_needed(src: Path, dst_wav: Path) -> Path:
    if src.suffix.lower() == ".wav":
        with src.open("rb") as audio:
            header = audio.read(12)
        if header[:4] == b"RIFF" and header[8:] == b"WAVE":
            return src
    ff = shutil.which("ffmpeg")
    if not ff:
        raise ValueError("FFmpeg is required to convert this audio container.")
    proc = subprocess.run([ff, "-y", *local_media_options(src), "-i", str(src), "-ar", "16000", "-ac", "1", str(dst_wav)], shell=False, capture_output=True, timeout=30, check=False, **hidden_popen_kwargs())
    if proc.returncode or not dst_wav.is_file():
        raise ValueError("Unsupported or invalid audio data.")
    return dst_wav


def _run_whisper_cli(binary: str, src: Path, tdir: Path, lang: str) -> str:
    cmd = [binary, str(src), "--model", _whisper_model_name(), "--fp16", "False", "--output_format", "txt", "--output_dir", str(tdir)]
    if lang in {"en", "de", "es"}:
        cmd += ["--language", lang]
    run_utf8(cmd, timeout=_STT_TIMEOUT, check=False)
    txt_p = tdir / f"{src.stem}.txt"
    return txt_p.read_text(encoding="utf-8", errors="replace").strip() if txt_p.is_file() else ""


def transcribe_audio_bytes(
    audio_bytes: bytes,
    *,
    filename: str = "input.wav",
    language: str = "",
    base: Path | None = None,
) -> tuple[str, str]:
    """Transcribe audio bytes locally via the fastest detected offline engine."""
    if not audio_bytes:
        return "", "none"
    info = detect_local_stt(base)
    if not info["available"]:
        return "", "none"
    engine, binary = str(info["engine"]), str(info["binary"])
    ext = Path(filename).suffix.lower()
    safe_ext = ext if ext in _AUDIO_EXTS else ".wav"
    lang = language.strip().lower()[:5]
    try:
        with tempfile.TemporaryDirectory(prefix="realm_stt_") as td:
            tdir = Path(td)
            src = tdir / f"input{safe_ext}"
            src.write_bytes(audio_bytes)
            if engine == "apple-speech":
                target = src if safe_ext in _APPLE_NATIVE_EXTS else _to_wav_if_needed(src, tdir / "input_16k.wav")
                txt = macos_speech.transcribe_file(target, language=lang or "en")
                if txt:
                    return txt, "apple-speech"
                if cli := shutil.which("whisper"):
                    return _run_whisper_cli(cli, _to_wav_if_needed(src, tdir / "input_16k.wav"), tdir, lang), "whisper-cli"
                return "", "apple-speech"
            wav = _to_wav_if_needed(src, tdir / "input_16k.wav")
            if engine == "whisper-cpp":
                out_prefix = tdir / "out"
                cmd = [binary, "-m", str(info["model_path"]), "-f", str(wav), "-otxt", "-of", str(out_prefix), "-np"]
                if lang in {"en", "de", "es"}:
                    cmd += ["-l", lang]
                run_utf8(cmd, timeout=_STT_TIMEOUT, check=False)
                txt_p = tdir / "out.txt"
                return (txt_p.read_text(encoding="utf-8", errors="replace").strip() if txt_p.is_file() else ""), engine
            if engine == "mlx-whisper":
                cmd = [binary, str(wav), "--output-format", "txt", "--output-dir", str(tdir)]
                if lang in {"en", "de", "es"}:
                    cmd += ["--language", lang]
                run_utf8(cmd, timeout=_STT_TIMEOUT, check=False)
                txt_p = tdir / f"{wav.stem}.txt"
                return (txt_p.read_text(encoding="utf-8", errors="replace").strip() if txt_p.is_file() else ""), engine
            return _run_whisper_cli(binary, wav, tdir, lang), engine
    except (OSError, ValueError, subprocess.SubprocessError):
        return "", engine
