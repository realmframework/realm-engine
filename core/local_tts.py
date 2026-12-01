"""Zero-dependency offline OS Text-to-Speech fallback (macOS say / Windows SAPI / Linux espeak)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from core.subprocess_utils import hidden_popen_kwargs

_TTS_TIMEOUT = 20
_PS_SCRIPT = (
    "Add-Type -AssemblyName System.Speech; "
    "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
    "$s.SetOutputToWaveFile($env:REALM_TTS_OUT); "
    "$s.Speak($env:REALM_TTS_TEXT); "
    "$s.Dispose()"
)


def is_available() -> bool:
    """Return True when a built-in offline OS speech synthesizer is present."""
    if sys.platform == "darwin":
        return Path("/usr/bin/say").is_file() or bool(shutil.which("say"))
    if sys.platform == "win32":
        return bool(shutil.which("powershell") or shutil.which("pwsh"))
    return bool(shutil.which("espeak-ng") or shutil.which("espeak"))


def synthesize_wav(text: str, *, language: str = "en") -> bytes:
    """Synthesize clean offline WAV bytes using the host OS speech engine (shell=False)."""
    clean = " ".join(str(text or "").split()).strip()[:1200]
    if not clean or not is_available():
        return b""
    lang = language.strip().lower()[:2]
    try:
        with tempfile.TemporaryDirectory(prefix="realm_tts_") as td:
            out_wav = Path(td) / "speech.wav"
            if sys.platform == "darwin":
                say = "/usr/bin/say" if Path("/usr/bin/say").is_file() else (shutil.which("say") or "")
                if not say:
                    return b""
                cmd = [say, "--file-format=WAVE", "--data-format=LEI16@22050", "-o", str(out_wav), "--", clean]
                res = subprocess.run(cmd, shell=False, capture_output=True, timeout=_TTS_TIMEOUT, check=False, **hidden_popen_kwargs())
                return out_wav.read_bytes() if res.returncode == 0 and out_wav.is_file() else b""
            if sys.platform == "win32":
                ps = shutil.which("powershell") or shutil.which("pwsh") or ""
                if not ps:
                    return b""
                env = {**os.environ, "REALM_TTS_TEXT": clean, "REALM_TTS_OUT": str(out_wav)}
                cmd = [ps, "-NoProfile", "-NonInteractive", "-Command", _PS_SCRIPT]
                res = subprocess.run(cmd, shell=False, env=env, capture_output=True, timeout=_TTS_TIMEOUT, check=False, **hidden_popen_kwargs())
                return out_wav.read_bytes() if res.returncode == 0 and out_wav.is_file() else b""
            esp = shutil.which("espeak-ng") or shutil.which("espeak") or ""
            if not esp:
                return b""
            cmd = [esp, "-w", str(out_wav)]
            if lang in {"en", "de", "es"}:
                cmd += ["-v", lang]
            cmd += ["--", clean]
            res = subprocess.run(cmd, shell=False, capture_output=True, timeout=_TTS_TIMEOUT, check=False, **hidden_popen_kwargs())
            return out_wav.read_bytes() if res.returncode == 0 and out_wav.is_file() else b""
    except (OSError, subprocess.SubprocessError):
        return b""
