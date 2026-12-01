"""Harness context engineering: auto-threshold compaction, prefix-safe trimming & tool-output spooler."""

from __future__ import annotations

import os
import re
from contextlib import suppress
from pathlib import Path

from core.db import atomic_write_text

_SAFE_ID_RE = re.compile(r"[^a-zA-Z0-9_-]+")
_ERR_HINT_RE = re.compile(r"(error|failed|failure|traceback|exception|assert|violation|denied|warning)", re.IGNORECASE)
_PATH_HINT_RE = re.compile(r"(?:[a-zA-Z0-9_.-]+/)+[a-zA-Z0-9_.-]+\.[a-zA-Z0-9]{1,8}")
SPOOL_DIR_NAME = ".harness_spool"


def should_auto_compact(used_tokens: int, max_tokens: int, turn_count: int) -> bool:
    """Trigger automatic compaction at >=75% context window or >=16 active turns."""
    if turn_count >= 16:
        return True
    return max_tokens > 0 and used_tokens >= int(max_tokens * 0.75)


def compact_history_deterministic(
    history: list[tuple[str, str]],
    existing_summary: str = "",
    *,
    keep_recent: int = 6,
    max_summary_chars: int = 3200,
) -> tuple[str, list[tuple[str, str]]]:
    """Deterministically compact older turns while preserving recent turns, paths & key decisions."""
    if len(history) <= keep_recent:
        return existing_summary.strip()[:max_summary_chars], list(history)
    older, recent = history[:-keep_recent], history[-keep_recent:]
    parts: list[str] = []
    if existing_summary.strip():
        parts.append(existing_summary.strip()[:1200])
    seen_paths: list[str] = []
    bullets: list[str] = []
    for q, a in older:
        q_clean = " ".join((q or "").split())[:140]
        a_clean = " ".join((a or "").split())[:180]
        if q_clean or a_clean:
            bullets.append(f"- Q: {q_clean} -> A: {a_clean}")
        for m in _PATH_HINT_RE.findall(f"{q}\n{a}"):
            if m not in seen_paths and len(seen_paths) < 16:
                seen_paths.append(m)
    if bullets:
        parts.append("Compacted earlier turns:\n" + "\n".join(bullets[-10:]))
    if seen_paths:
        parts.append("Referenced files: " + ", ".join(seen_paths))
    return "\n\n".join(parts)[:max_summary_chars], recent


def truncate_tool_output(
    output: str,
    run_id: str,
    step: int,
    *,
    root: Path | None = None,
    max_chars: int = 4000,
) -> dict[str, object]:
    """Keep head + error-priority lines + tail within max_chars and spool full output to disk."""
    raw = str(output or "")
    if len(raw) <= max_chars:
        return {"text": raw, "truncated": False, "spool_path": "", "total_chars": len(raw)}
    spool_rel = ""
    if root is not None:
        safe_id = _SAFE_ID_RE.sub("_", run_id or "run")[:40] or "run"
        spool_dir = root.resolve() / SPOOL_DIR_NAME
        if not spool_dir.is_symlink():
            spool_dir.mkdir(parents=True, exist_ok=True)
            fname = f"{safe_id}_s{max(0, int(step))}.log"
            target = (spool_dir / fname).resolve()
            if target.is_relative_to(spool_dir.resolve()) and not target.is_symlink():
                atomic_write_text(target, raw)
                if os.name != "nt":
                    with suppress(OSError):
                        os.chmod(target, 0o600)
                spool_rel = f"{SPOOL_DIR_NAME}/{fname}"

    lines = raw.splitlines()
    head = "\n".join(lines[:18])[: max_chars // 3]
    tail = "\n".join(lines[-22:])[-(max_chars // 3) :]
    err_lines = [ln[:220] for ln in lines[18:-22] if _ERR_HINT_RE.search(ln)][:14]
    middle = ("\n--- key error/warning lines ---\n" + "\n".join(err_lines)) if err_lines else ""
    note = (
        f"\n... [truncated {len(raw)} chars; full log spooled at {spool_rel}] ...\n"
        if spool_rel
        else f"\n... [truncated {len(raw)} chars total] ...\n"
    )
    combined = (head + middle + note + tail)[:max_chars]
    return {"text": combined, "truncated": True, "spool_path": spool_rel, "total_chars": len(raw)}


def trim_agent_messages(
    messages: list[dict[str, object]],
    *,
    max_chars: int = 48_000,
    keep_tail: int = 8,
) -> list[dict[str, object]]:
    """Keep byte-stable prefix (system + goal) + compact summary + verbatim recent tail messages."""
    if len(messages) <= keep_tail + 2:
        return list(messages)
    total = sum(len(str(m.get("content") or "")) for m in messages)
    if total <= max_chars:
        return list(messages)
    head = messages[:2]
    cut = max(2, len(messages) - keep_tail)
    while cut > 2 and (messages[cut].get("role") == "tool" or (cut < len(messages) and messages[cut - 1].get("responses_items"))):
        cut -= 1
    middle = messages[2:cut]
    tail = messages[cut:]
    if not middle:
        return list(messages)
    notes: list[str] = []
    for msg in middle:
        role = str(msg.get("role") or "")
        snippet = " ".join(str(msg.get("content") or "").split())[:140]
        if snippet:
            notes.append(f"- [{role}] {snippet}")
    recap: dict[str, object] = {
        "role": "user",
        "content": "<compacted_agent_steps>\nEarlier exploration steps summarized to save context:\n"
        + "\n".join(notes[-12:])
        + "\n</compacted_agent_steps>",
    }
    return [*head, recap, *tail]
