"""Zero-bloat offline Speech-to-Text (whisper-cpp / mlx_whisper / whisper CLI) with shell=False safety."""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from core.runtime import data_root

_STT_TIMEOUT = 60
_AUDIO_EXTS = frozenset({".wav", ".mp3", ".m4a", ".ogg", ".webm", ".flac"})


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
    """Detect available local offline Whisper engine without bundling heavy binaries."""
    root = base or data_root()
    wcpp = shutil.which("whisper-cli") or shutil.which("whisper-cpp")
    wmodel = _find_whisper_cpp_model(root) if wcpp else None
    if wcpp and wmodel:
        return {"available": True, "engine": "whisper-cpp", "binary": wcpp, "model_path": str(wmodel), "install_hint": _install_hint()}
    if mlx := shutil.which("mlx_whisper"):
        return {"available": True, "engine": "mlx-whisper", "binary": mlx, "model_path": "", "install_hint": _install_hint()}
    if cli := shutil.which("whisper"):
        return {"available": True, "engine": "whisper-cli", "binary": cli, "model_path": "", "install_hint": _install_hint()}
    return {"available": False, "engine": "none", "binary": "", "model_path": "", "install_hint": _install_hint()}


def _to_wav_if_needed(src: Path, dst_wav: Path) -> Path:
    if src.suffix.lower() == ".wav":
        return src
    ff = shutil.which("ffmpeg")
    if not ff:
        return src
    proc = subprocess.run([ff, "-y", "-i", str(src), "-ar", "16000", "-ac", "1", str(dst_wav)], shell=False, capture_output=True, timeout=30, check=False)
    return dst_wav if proc.returncode == 0 and dst_wav.is_file() else src


def transcribe_audio_bytes(
    audio_bytes: bytes,
    *,
    filename: str = "input.wav",
    language: str = "",
    base: Path | None = None,
) -> tuple[str, str]:
    """Transcribe audio bytes locally via the best detected offline Whisper engine."""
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
            if engine == "whisper-cpp":
                wav = _to_wav_if_needed(src, tdir / "input_16k.wav")
                out_prefix = tdir / "out"
                cmd = [binary, "-m", str(info["model_path"]), "-f", str(wav), "-otxt", "-of", str(out_prefix), "-np"]
                if lang in {"en", "de", "es"}:
                    cmd += ["-l", lang]
                subprocess.run(cmd, shell=False, capture_output=True, text=True, timeout=_STT_TIMEOUT, check=False)
                txt_p = tdir / "out.txt"
                return (txt_p.read_text(encoding="utf-8", errors="replace").strip() if txt_p.is_file() else ""), engine
            if engine == "mlx-whisper":
                cmd = [binary, str(src), "--output-format", "txt", "--output-dir", str(tdir)]
                if lang in {"en", "de", "es"}:
                    cmd += ["--language", lang]
                subprocess.run(cmd, shell=False, capture_output=True, text=True, timeout=_STT_TIMEOUT, check=False)
                txt_p = tdir / f"{src.stem}.txt"
                return (txt_p.read_text(encoding="utf-8", errors="replace").strip() if txt_p.is_file() else ""), engine
            cmd = [binary, str(src), "--output_format", "txt", "--output_dir", str(tdir)]
            if lang in {"en", "de", "es"}:
                cmd += ["--language", lang]
            subprocess.run(cmd, shell=False, capture_output=True, text=True, timeout=_STT_TIMEOUT, check=False)
            txt_p = tdir / f"{src.stem}.txt"
            return (txt_p.read_text(encoding="utf-8", errors="replace").strip() if txt_p.is_file() else ""), engine
    except (OSError, subprocess.SubprocessError):
        return "", engine
