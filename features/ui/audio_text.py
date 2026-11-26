"""Prepare bounded text for local or explicitly permitted cloud speech."""

import re


def truncate_speech_text(text: str, max_chars: int = 4000) -> str:
    cleaned = re.sub(r"[*`#]+", "", text).strip()
    if len(cleaned) <= max_chars:
        return cleaned
    window = cleaned[:max_chars]
    last_stop = max(window.rfind(". "), window.rfind("! "), window.rfind("? "), window.rfind("\n"))
    return window[: last_stop + 1].strip() if last_stop > max_chars // 2 else window.strip()


def speech_error_detail(status: int) -> str:
    if status in {401, 403}:
        return f"Speech provider rejected credentials (HTTP {status}). Check your API key in Settings."
    return "Speech provider rate limit or quota reached (HTTP 429). Wait a moment and try again." if status == 429 else f"Speech synthesis failed (HTTP {status})."
