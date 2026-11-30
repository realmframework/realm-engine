"""Shared provider HTTP error extraction (secret-scrubbed) and Anthropic message normalization."""

from __future__ import annotations

import json
import re

import httpx

from core.net_security import scrub_secrets


def _format_error_json(data: object) -> str:
    err = data.get("error") if isinstance(data, dict) else None
    msg = err.get("message") if isinstance(err, dict) else (data.get("detail") if isinstance(data, dict) else "")
    clean = scrub_secrets(re.sub(r"\s+", " ", str(msg or "")).strip())[:160]
    return f" ({clean})" if clean else ""


def extract_provider_error_detail(resp: httpx.Response) -> str:
    """Return a concise sanitized error hint from an HTTP >= 400 provider JSON body."""
    try:
        return _format_error_json(resp.json())
    except Exception:
        return ""


async def read_stream_error_detail(resp: httpx.Response) -> str:
    """Read up to 4 KiB from a failed streamed provider response and return a sanitized hint."""
    buf = bytearray()
    try:
        if resp.is_stream_consumed:
            buf.extend(resp.content[:4096])
        else:
            async for chunk in resp.aiter_bytes():
                buf.extend(chunk[: max(0, 4096 - len(buf))])
                if len(buf) >= 4096:
                    break
        return _format_error_json(json.loads(buf.decode("utf-8", errors="replace")))
    except Exception:
        return ""


def normalize_anthropic_chat_messages(messages: list[dict[str, str]]) -> list[dict[str, str]]:
    """Enforce Anthropic's strict alternating non-empty user/assistant turn rules."""
    out: list[dict[str, str]] = []
    for m in messages:
        role, content = str(m.get("role") or ""), str(m.get("content") or "").strip()
        if role == "system" or not content:
            continue
        norm_role = "assistant" if role == "assistant" else "user"
        if not out and norm_role != "user":
            continue
        if out and out[-1]["role"] == norm_role:
            out[-1] = {"role": norm_role, "content": f"{out[-1]['content']}\n\n{content}"}
        else:
            out.append({"role": norm_role, "content": content})
    return out
