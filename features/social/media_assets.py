"""Local Media Bin storage, ffprobe inspection, safe streaming resolution & TTS voiceover synthesis."""

from __future__ import annotations

import shutil
import uuid
from pathlib import Path

from core import local_tts
from core.db import atomic_write_bytes
from core.media_inputs import local_media_options
from core.subprocess_utils import run_utf8
from features.social import store

VIDEO_EXTS = frozenset({".mp4", ".mov", ".webm", ".m4v"})
IMAGE_EXTS = frozenset({".png", ".jpg", ".jpeg", ".webp"})
AUDIO_EXTS = frozenset({".mp3", ".wav", ".m4a", ".aac", ".ogg"})
ALLOWED_MEDIA_EXTS = VIDEO_EXTS | IMAGE_EXTS | AUDIO_EXTS
EXPORT_VIEW_EXTS = frozenset({".mp4", ".png", ".pdf", ".srt"})
MAX_MEDIA_BYTES = 120 * 1024 * 1024

MIME_MAP: dict[str, str] = {
    ".mp4": "video/mp4", ".mov": "video/quicktime", ".webm": "video/webm", ".m4v": "video/mp4",
    ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp",
    ".mp3": "audio/mpeg", ".wav": "audio/wav", ".m4a": "audio/mp4", ".aac": "audio/aac", ".ogg": "audio/ogg",
    ".pdf": "application/pdf", ".srt": "text/plain; charset=utf-8",
}


def media_kind_for_ext(ext: str) -> str:
    low = ext.lower()
    return "video" if low in VIDEO_EXTS else ("image" if low in IMAGE_EXTS else ("audio" if low in AUDIO_EXTS else ""))


def media_dir(root: Path, area: str) -> Path:
    mdir = store.exports_dir(root, area) / "media"
    if mdir.is_symlink():
        raise ValueError("Social media directory cannot be a symbolic link.")
    mdir.mkdir(parents=True, exist_ok=True)
    return mdir


def _resolve_in_dir(base_dir: Path, filename: str, allowed_exts: frozenset[str], label: str) -> Path:
    clean = (filename or "").strip()
    if not clean or "/" in clean or "\\" in clean or ".." in clean or clean.startswith("."):
        raise ValueError(f"Invalid {label} filename.")
    base = base_dir.resolve()
    cand = (base / clean).resolve()
    if not cand.is_relative_to(base) or cand.is_symlink() or not cand.is_file():
        raise FileNotFoundError(f"{label.title()} file not found.")
    if cand.suffix.lower() not in allowed_exts:
        raise ValueError(f"Unsupported {label} extension.")
    return cand


def resolve_media_file(root: Path, area: str, filename: str) -> Path:
    return _resolve_in_dir(media_dir(root, area), filename, ALLOWED_MEDIA_EXTS, "media asset")


def resolve_export_file(root: Path, area: str, filename: str) -> Path:
    return _resolve_in_dir(store.exports_dir(root, area), filename, EXPORT_VIEW_EXTS, "export")


def probe_duration(path: Path) -> float:
    """Probe clip duration in seconds via ffprobe (returns 0.0 for images or when ffprobe absent)."""
    ffprobe = shutil.which("ffprobe")
    if not ffprobe or path.suffix.lower() in IMAGE_EXTS:
        return 0.0
    try:
        proc = run_utf8([ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", *local_media_options(path), str(path)], timeout=5.0, check=False)
        return round(max(0.0, float(proc.stdout.strip())), 2) if proc.returncode == 0 and proc.stdout.strip() else 0.0
    except (OSError, ValueError):
        return 0.0


def has_audio_stream(path: Path) -> bool:
    """Return True when ffprobe detects at least one audio stream in the media file."""
    ffprobe = shutil.which("ffprobe")
    if not ffprobe or path.suffix.lower() in IMAGE_EXTS:
        return False
    try:
        proc = run_utf8([ffprobe, "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=codec_type", "-of", "default=noprint_wrappers=1:nokey=1", *local_media_options(path), str(path)], timeout=5.0, check=False)
        return proc.returncode == 0 and "audio" in proc.stdout.lower()
    except OSError:
        return False


def asset_metadata(path: Path) -> dict[str, object]:
    st, kind = path.stat(), media_kind_for_ext(path.suffix)
    return {
        "name": path.name, "kind": kind, "size_bytes": st.st_size,
        "duration_sec": probe_duration(path) if kind in {"video", "audio"} else 0.0,
        "url": f"/api/social/media/{path.name}", "mtime": int(st.st_mtime),
    }


def list_media_assets(root: Path, area: str) -> list[dict[str, object]]:
    mdir = media_dir(root, area)
    try:
        items = [p for p in mdir.iterdir() if p.is_file() and not p.is_symlink() and p.suffix.lower() in ALLOWED_MEDIA_EXTS]
    except OSError:
        return []
    items.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return [asset_metadata(p) for p in items[:60]]


def save_media_upload(root: Path, area: str, raw_filename: str, data: bytes) -> dict[str, object]:
    if not data:
        raise ValueError("Uploaded media file is empty.")
    if len(data) > MAX_MEDIA_BYTES:
        raise ValueError("Media clip exceeds 120 MB limit.")
    ext = Path(raw_filename or "").suffix.lower()
    if ext not in ALLOWED_MEDIA_EXTS:
        raise ValueError("Supported local clips: .mp4, .mov, .webm, .png, .jpg, .webp, .mp3, .wav, .m4a.")
    fname = f"{store.slugify(Path(raw_filename or 'clip').stem, fallback='clip')[:36]}-{uuid.uuid4().hex[:6]}{ext}"
    dest = media_dir(root, area) / fname
    atomic_write_bytes(dest, data)
    return asset_metadata(dest)


def delete_media_asset(root: Path, area: str, filename: str) -> bool:
    try:
        path = resolve_media_file(root, area, filename)
    except FileNotFoundError:
        return False
    path.unlink(missing_ok=True)
    return True


def synthesize_voiceover_asset(root: Path, area: str, text: str, language: str = "en", title: str = "voiceover") -> dict[str, object]:
    """Generate an offline voiceover WAV track into the Social Media Bin via system TTS."""
    wav = local_tts.synthesize_wav(text.strip()[:3500], language=language or "en")
    if not wav:
        raise RuntimeError("Local voiceover synthesizer is unavailable on this OS. Upload an .mp3/.wav audio file instead.")
    fname = f"vo-{store.slugify(title or 'voiceover', fallback='voiceover')[:32]}-{uuid.uuid4().hex[:6]}.wav"
    dest = media_dir(root, area) / fname
    atomic_write_bytes(dest, wav)
    return asset_metadata(dest)
