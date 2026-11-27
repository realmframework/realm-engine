"""Pure provider-agnostic tool-calling payload sanitizers and Anthropic/OpenAI message mappers."""

from __future__ import annotations

import json
import re
from typing import Any
from uuid import uuid4

import httpx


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


def to_anthropic_messages(messages: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    sys_parts = [str(m.get("content") or "") for m in messages if m.get("role") == "system" and m.get("content")]
    sys_blocks: list[dict[str, Any]] = [{"type": "text", "text": "\n\n".join(sys_parts), "cache_control": {"type": "ephemeral"}}] if sys_parts else []
    out: list[dict[str, Any]] = []
    for m in messages:
        role = str(m.get("role") or "")
        if role == "system":
            continue
        if role == "tool":
            out.append({"role": "user", "content": [{"type": "tool_result", "tool_use_id": str(m.get("tool_call_id") or "tc"), "content": str(m.get("content") or "")}]})
        elif role == "assistant" and isinstance(m.get("tool_calls"), list) and m["tool_calls"]:
            blocks: list[dict[str, Any]] = [{"type": "text", "text": str(m["content"])}] if str(m.get("content") or "").strip() else []
            for tc in m["tool_calls"]:
                fn: dict[str, Any] = tc["function"] if isinstance(tc, dict) and isinstance(tc.get("function"), dict) else {}
                blocks.append({"type": "tool_use", "id": str((tc.get("id") if isinstance(tc, dict) else "") or f"tc_{uuid4().hex[:8]}"), "name": str(fn.get("name") or ""), "input": parse_json_args(fn.get("arguments"))})
            out.append({"role": "assistant", "content": blocks})
        else:
            out.append({"role": "assistant" if role == "assistant" else "user", "content": str(m.get("content") or "")})
    return sys_blocks, out


def sanitize_openai_messages(messages: list[dict[str, Any]], provider: str, model: str) -> list[dict[str, Any]]:
    """Preserve reasoning_content for thinking models (Kimi/DeepSeek) and normalize empty tool-call content."""
    keep_rc = provider in {"kimi", "deepseek"} or "reason" in model.lower()
    out: list[dict[str, Any]] = []
    for m in messages:
        row = dict(m)
        if row.get("role") == "assistant" and row.get("tool_calls"):
            if not row.get("content"):
                row["content"] = None
            if keep_rc:
                row.setdefault("reasoning_content", "")
            else:
                row.pop("reasoning_content", None)
        elif not keep_rc:
            row.pop("reasoning_content", None)
        out.append(row)
    return out


def extract_provider_error_detail(resp: httpx.Response) -> str:
    """Return a concise sanitized error hint from an HTTP >= 400 provider JSON body."""
    try:
        data = resp.json()
        err = data.get("error") if isinstance(data, dict) else None
        msg = err.get("message") if isinstance(err, dict) else (data.get("detail") if isinstance(data, dict) else "")
        clean = re.sub(r"\s+", " ", str(msg or "")).strip()[:160]
        return f" ({clean})" if clean else ""
    except Exception:
        return ""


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


def openai_responses_payload(
    model: str, messages: list[dict[str, Any]], tools: list[dict[str, Any]], max_tokens: int, effort: str,
) -> dict[str, Any]:
    """Convert the browser conversation to native, stateless Responses API items."""
    inputs: list[dict[str, Any]] = []
    for msg in messages:
        if msg.get("responses_items"):
            inputs.extend(msg["responses_items"])
        elif msg["role"] == "tool":
            inputs.append({"type": "function_call_output", "call_id": msg["tool_call_id"], "output": msg["content"]})
        else:
            inputs.append({"role": msg["role"], "content": msg["content"]})
    body: dict[str, Any] = {
        "model": model, "input": inputs, "store": False, "max_output_tokens": max_tokens,
        "reasoning": {"effort": effort}, "include": ["reasoning.encrypted_content"],
    }
    if tools:
        body["tools"] = [{"type": "function", **tool["function"], "strict": False} for tool in tools]
        body["parallel_tool_calls"] = False
    return body


def assistant_tool_step(text: str, calls: list[dict[str, Any]], responses_items: object = None) -> dict[str, Any]:
    if responses_items:
        return {"role": "assistant", "responses_items": responses_items}
    return {
        "role": "assistant",
        "content": text or None,
        "tool_calls": [
            {"id": call["id"], "type": "function",
             "function": {"name": call["name"], "arguments": json.dumps(call.get("arguments") or {})}}
            for call in calls
        ],
    }
