"""Restrict FFmpeg inputs to single-file, supported media containers."""

from pathlib import Path

_DEMUXERS = {
    ".aac": "aac", ".flac": "flac", ".m4a": "mov", ".m4v": "mov", ".mov": "mov",
    ".mp3": "mp3", ".mp4": "mov", ".ogg": "ogg", ".wav": "wav", ".webm": "matroska",
    ".png": "png_pipe", ".jpg": "jpeg_pipe", ".jpeg": "jpeg_pipe", ".webp": "webp_pipe",
}


def local_media_options(path: Path) -> list[str]:
    demuxer = _DEMUXERS.get(path.suffix.lower())
    if not demuxer:
        raise ValueError("Unsupported local media container.")
    options = ["-protocol_whitelist", "file", "-f", demuxer]
    if demuxer == "mov":
        options += ["-enable_drefs", "0"]
    return options
