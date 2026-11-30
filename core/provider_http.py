"""Shared provider HTTP error extraction (secret-scrubbed), Anthropic normalization, and Responses helpers."""

from __future__ import annotations

import json
import re
from typing import Any

import httpx

from core.net_security import scrub_secrets
from core.provider_caps import normalize_reasoning_effort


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


def responses_chat_payload(
    provider: str, model: str, messages: list[dict[str, str]], max_tokens: int,
    effort: str | None, *, stream: bool = False, json_object: bool = False,
) -> dict[str, Any]:
    """Build a stateless /v1/responses payload for streaming chat or structured JSON turns."""
    inputs = [
        {"role": str(m.get("role") or "user"), "content": str(m.get("content") or "")}
        for m in messages if str(m.get("content") or "").strip()
    ]
    cap = max(max_tokens, 4096) if stream else max(max_tokens, 2048)
    body: dict[str, Any] = {"model": model, "input": inputs, "store": False, "max_output_tokens": cap}
    if norm_effort := normalize_reasoning_effort(provider, model, effort, default_if_required=False):
        body["reasoning"] = {"effort": norm_effort}
    if stream:
        body["stream"] = True
    if json_object:
        body["text"] = {"format": {"type": "json_object"}}
    return body


def responses_tool_payload(
    model: str, messages: list[dict[str, Any]], tools: list[dict[str, Any]], max_tokens: int, effort: str,
) -> dict[str, Any]:
    """Convert a tool conversation to native, stateless Responses API items."""
    inputs: list[dict[str, Any]] = []
    for msg in messages:
        if msg.get("responses_items"):
            inputs.extend(msg["responses_items"])
        elif msg["role"] == "tool":
            inputs.append({"type": "function_call_output", "call_id": msg["tool_call_id"], "output": msg["content"]})
        elif msg["role"] == "assistant" and isinstance(msg.get("tool_calls"), list) and msg["tool_calls"]:
            if str(msg.get("content") or "").strip():
                inputs.append({"role": "assistant", "content": str(msg["content"])})
            for tc in msg["tool_calls"]:
                if not isinstance(tc, dict):
                    continue
                fn: dict[str, Any] = tc["function"] if isinstance(tc.get("function"), dict) else {}
                inputs.append({"type": "function_call", "call_id": str(tc.get("id") or ""), "name": str(fn.get("name") or ""), "arguments": str(fn.get("arguments") or "{}")})
        else:
            inputs.append({"role": msg["role"], "content": msg["content"]})
    body: dict[str, Any] = {"model": model, "input": inputs, "store": False, "max_output_tokens": max_tokens, "reasoning": {"effort": effort}, "include": ["reasoning.encrypted_content"]}
    if tools:
        body["tools"] = [{"type": "function", **tool["function"], "strict": False} for tool in tools]
        body["parallel_tool_calls"] = False
    return body


def extract_responses_text(data: object) -> str:
    """Extract assistant output text from a non-streaming /v1/responses JSON response."""
    if not isinstance(data, dict):
        raise ValueError("Empty provider response")
    if isinstance(ot := data.get("output_text"), str) and ot.strip():
        return ot
    parts: list[str] = []
    if isinstance(output := data.get("output"), list):
        for item in output:
            if isinstance(item, dict) and item.get("type") == "message" and isinstance(content := item.get("content"), list):
                for part in content:
                    if isinstance(part, dict) and part.get("type") in {"output_text", "text"}:
                        parts.append(str(part.get("text") or ""))
    joined = "".join(parts)
    if not joined.strip():
        raise ValueError("Empty provider response")
    return joined


def extract_responses_stream_chunk(payload: dict[str, object]) -> tuple[str, str, dict[str, int]]:
    """Extract (content_delta, thinking_delta, usage) from an OpenAI/xAI /v1/responses SSE frame."""
    ev_type = str(payload.get("type") or "")
    if ev_type == "response.output_text.delta":
        return str(payload.get("delta") or ""), "", {}
    if ev_type in {"response.reasoning_summary_text.delta", "response.reasoning_text.delta"}:
        return "", str(payload.get("delta") or ""), {}
    if ev_type in {"response.completed", "response.done"} and isinstance(resp := payload.get("response"), dict):
        usage: dict[str, int] = {}
        if isinstance(u := resp.get("usage"), dict):
            in_t, out_t = u.get("input_tokens", u.get("prompt_tokens")), u.get("output_tokens", u.get("completion_tokens"))
            if type(in_t) is int:
                usage["prompt_tokens"] = in_t
            if type(out_t) is int:
                usage["completion_tokens"] = out_t
            det = u.get("input_tokens_details", u.get("input_token_details", u.get("prompt_tokens_details")))
            if isinstance(det, dict) and type(det.get("cached_tokens")) is int:
                usage["cache_read_tokens"] = int(det["cached_tokens"])
        return "", "", usage
    return "", "", {}
