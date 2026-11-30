"""Pure provider-agnostic tool-calling payload sanitizers and Anthropic/OpenAI message mappers."""

from __future__ import annotations

import json
import re
from typing import Any
from uuid import uuid4

import httpx

from core.provider_caps import anthropic_tool_call_id, mistral_tool_call_id
from core.provider_http import (
    extract_provider_error_detail as extract_provider_error_detail,
)
from core.provider_http import (
    normalize_anthropic_chat_messages as normalize_anthropic_chat_messages,
)
from core.provider_http import (
    responses_tool_payload as responses_tool_payload,
)


def parse_json_args(raw: object) -> dict[str, object]:
    if isinstance(raw, dict):
        return dict(raw)
    if isinstance(raw, str) and raw.strip().startswith("{"):
        try:
            obj = json.loads(raw)
            return dict(obj) if isinstance(obj, dict) else {}
        except ValueError:
            return {}
    return {}


def to_anthropic_tools(tools: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = [
        {"name": str(fn["name"]), "description": str(fn.get("description") or ""), "input_schema": fn.get("parameters") or {"type": "object", "properties": {}}}
        for t in tools
        if isinstance((fn := t.get("function") if isinstance(t.get("function"), dict) else t), dict) and fn.get("name")
    ]
    if out:
        out[-1]["cache_control"] = {"type": "ephemeral"}
    return out


def _as_blocks(content: str | list[dict[str, Any]]) -> list[dict[str, Any]]:
    if isinstance(content, list):
        return list(content)
    return [{"type": "text", "text": content}] if content.strip() else []


def _append_anthropic(out: list[dict[str, Any]], role: str, content: str | list[dict[str, Any]]) -> None:
    if (isinstance(content, str) and not content.strip()) or (isinstance(content, list) and not content):
        return
    if not out and role != "user":
        return
    if out and out[-1]["role"] == role:
        prev = out[-1]["content"]
        out[-1]["content"] = f"{prev}\n\n{content}" if (isinstance(prev, str) and isinstance(content, str)) else [*_as_blocks(prev), *_as_blocks(content)]
    else:
        out.append({"role": role, "content": content})


def to_anthropic_messages(messages: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    sys_parts = [str(m.get("content") or "") for m in messages if m.get("role") == "system" and str(m.get("content") or "").strip()]
    sys_blocks: list[dict[str, Any]] = [{"type": "text", "text": "\n\n".join(sys_parts), "cache_control": {"type": "ephemeral"}}] if sys_parts else []
    out: list[dict[str, Any]] = []
    for m in messages:
        role = str(m.get("role") or "")
        if role == "system":
            continue
        if role == "tool":
            tid = anthropic_tool_call_id(str(m.get("tool_call_id") or "tc"))
            _append_anthropic(out, "user", [{"type": "tool_result", "tool_use_id": tid, "content": str(m.get("content") or "")}])
        elif role == "assistant" and isinstance(m.get("tool_calls"), list) and m["tool_calls"]:
            blocks: list[dict[str, Any]] = [{"type": "text", "text": str(m["content"])}] if str(m.get("content") or "").strip() else []
            for tc in m["tool_calls"]:
                fn: dict[str, Any] = tc["function"] if isinstance(tc, dict) and isinstance(tc.get("function"), dict) else {}
                raw_id = str((tc.get("id") if isinstance(tc, dict) else "") or f"tc_{uuid4().hex[:8]}")
                blocks.append({"type": "tool_use", "id": anthropic_tool_call_id(raw_id), "name": str(fn.get("name") or ""), "input": parse_json_args(fn.get("arguments"))})
            _append_anthropic(out, "assistant", blocks)
        else:
            _append_anthropic(out, "assistant" if role == "assistant" else "user", str(m.get("content") or ""))
    return sys_blocks, out


def sanitize_openai_messages(messages: list[dict[str, Any]], provider: str, model: str) -> list[dict[str, Any]]:
    """Preserve reasoning_content/signatures and normalize Mistral 9-char tool IDs & tool names."""
    keep_rc = provider in {"kimi", "deepseek"} or "reason" in model.lower()
    out, id_to_name = [], {}
    for m in messages:
        row = dict(m)
        if row.get("role") == "tool":
            raw_tid = str(row.get("tool_call_id") or "")
            if provider == "mistral":
                row["tool_call_id"] = mistral_tool_call_id(raw_tid)
                if not row.get("name") and raw_tid in id_to_name:
                    row["name"] = id_to_name[raw_tid]
            elif provider != "custom":
                row.pop("name", None)
        if row.get("role") == "assistant" and isinstance(row.get("tool_calls"), list) and row["tool_calls"]:
            norm_calls: list[dict[str, Any]] = []
            for tc in row["tool_calls"]:
                if not isinstance(tc, dict):
                    continue
                item = dict(tc)
                raw_id = str(item.get("id") or "")
                fn = item.get("function")
                if isinstance(fn, dict) and fn.get("name") and raw_id:
                    id_to_name[raw_id] = str(fn["name"])
                if provider == "mistral":
                    item["id"] = mistral_tool_call_id(raw_id)
                norm_calls.append(item)
            row["tool_calls"] = norm_calls
            if not row.get("content") and provider not in {"kimi", "deepseek", "mistral"}:
                row["content"] = None
            if keep_rc:
                row.setdefault("reasoning_content", "")
            else:
                row.pop("reasoning_content", None)
        elif not keep_rc:
            row.pop("reasoning_content", None)
        out.append(row)
    return out


def retry_delay_for_status(resp: httpx.Response, attempt: int) -> float | None:
    """Return bounded retry delay (seconds) for transient HTTP 429/503 responses, else None."""
    if resp.status_code not in {429, 503}:
        return None
    raw_hdr = (resp.headers.get("retry-after") or "").strip()
    if raw_hdr:
        try:
            return min(15.0, max(1.2, float(raw_hdr) + 0.4))
        except ValueError:
            pass
    hint = extract_provider_error_detail(resp) or (resp.text[:300] if isinstance(resp.text, str) else "")
    if (m := re.search(r"after\s+(\d+(?:\.\d+)?)\s*s", hint, re.IGNORECASE)) is not None:
        return min(15.0, max(1.2, float(m.group(1)) + 0.5))
    return min(15.0, 2.2 * (attempt + 1))
