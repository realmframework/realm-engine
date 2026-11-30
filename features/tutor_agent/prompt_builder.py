"""Prefix-stable prompt construction and multi-provider thinking/cache/telemetry parsing."""

import re
from typing import Any

from core.chat_prompts import (
    MAX_CHUNK_CHARS as MAX_CHUNK_CHARS,
)
from core.chat_prompts import (
    MAX_CONTEXT_CHARS as MAX_CONTEXT_CHARS,
)
from core.chat_prompts import (
    build_stream_messages as build_stream_messages,
)
from core.net_security import scrub_secrets
from core.provider_adapters import parse_wire_stream_frame

_THINK_RE = re.compile(r"<think>([\s\S]*?)</think>", re.IGNORECASE)


def extract_stream_error(payload: dict[str, Any]) -> str:
    """Return a concise, secret-redacted error detail if a provider SSE frame reports an in-band failure."""
    if payload.get("type") == "response.failed":
        resp = payload.get("response")
        err = resp.get("error") if isinstance(resp, dict) else None
        raw = str(err.get("message") or err.get("code") or "Provider response failed") if isinstance(err, dict) else str(err or "Provider response failed")
        return scrub_secrets(raw)[:240]
    if payload.get("type") == "error" or payload.get("error"):
        err = payload.get("error")
        raw = str(err.get("message") or err.get("type") or "Provider stream error") if isinstance(err, dict) else str(err or payload.get("message") or "Provider stream error")
        return scrub_secrets(raw)[:240]
    return ""


def extract_stream_chunk(provider: str, payload: dict[str, Any]) -> tuple[str, str, dict[str, int]]:
    """Delegate stream frame parsing to the polymorphic protocol adapter."""
    return parse_wire_stream_frame(provider, payload)


def split_inline_think_tags(text: str) -> tuple[str, str]:
    """Extract optional <think>...</think> blocks emitted inline by local reasoning models."""
    thoughts = [m.group(1).strip() for m in _THINK_RE.finditer(text) if m.group(1).strip()]
    if not thoughts:
        return text, ""
    return _THINK_RE.sub("", text).strip(), "\n\n".join(thoughts)
