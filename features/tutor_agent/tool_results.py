"""Normalize provider tool results without exposing provider-specific state to the UI."""

import json
import re
from typing import Any
from uuid import uuid4

from core import tool_payloads as _tp
from core.tool_messages import chat_tool_call, message_text

_MAX_TOOL_CALLS = 32
_MAX_RESPONSE_CHARS = 128_000
_FALLBACK_CALL_RE = re.compile(r"<tool_call>\s*(\{[\s\S]*?\})\s*</tool_call>", re.IGNORECASE)


def parse_fallback_tool_calls(text: str) -> tuple[str, list[dict[str, Any]]]:
    """Extract inline <tool_call>{...}</tool_call> JSON invocations emitted by compact local models."""
    calls: list[dict[str, Any]] = []
    for index, m in enumerate(_FALLBACK_CALL_RE.finditer(text or "")):
        if index >= _MAX_TOOL_CALLS:
            raise ValueError("Model returned too many tool calls.")
        obj = _tp.parse_json_args(m.group(1))
        if str(obj.get("name") or "").strip() and isinstance(args := obj.get("arguments"), dict):
            calls.append({"id": f"tc_{uuid4().hex[:8]}", "name": str(obj["name"]).strip(), "arguments": args})
    return (_FALLBACK_CALL_RE.sub("", text or "").strip() if calls else (text or "")), calls


def _bounded_blocks(value: object) -> list[Any]:
    if not isinstance(value, list):
        return []
    if len(value) > _MAX_TOOL_CALLS:
        raise ValueError("Model returned too many response blocks.")
    return value


def parse_tool_response(provider: str, data: dict[str, Any], *, allow_text_tool_calls: bool = False) -> dict[str, Any]:
    usage: dict[str, int] = {}
    calls: list[dict[str, Any]] = []
    text, thinking, assistant_content = "", "", None
    if provider == "anthropic":
        if isinstance((u := data.get("usage")), dict):
            usage = {"prompt_tokens": int(u.get("input_tokens") or 0), "completion_tokens": int(u.get("output_tokens") or 0), "cache_read_tokens": int(u.get("cache_read_input_tokens") or 0)}
        raw_blks = data.get("content")
        for blk in _bounded_blocks(raw_blks):
            if not isinstance(blk, dict):
                continue
            if blk.get("type") == "text":
                text += str(blk.get("text") or "")
            elif blk.get("type") == "thinking":
                thinking += str(blk.get("thinking") or "")
            elif blk.get("type") == "tool_use" and blk.get("name"):
                calls.append({"id": str(blk.get("id") or f"tc_{uuid4().hex[:8]}"), "name": str(blk["name"]), "arguments": _tp.parse_json_args(blk.get("input"))})
    elif provider == "ollama":
        msg: dict[str, Any] = data["message"] if isinstance(data.get("message"), dict) else {}
        assistant_content = msg.get("content")
        text, thinking = str(assistant_content or ""), str(msg.get("thinking") or "")
        usage = {"prompt_tokens": int(data.get("prompt_eval_count") or 0), "completion_tokens": int(data.get("eval_count") or 0), "cache_read_tokens": 0}
        raw_tcs = msg.get("tool_calls")
        for tc in _bounded_blocks(raw_tcs):
            fn: dict[str, Any] = tc["function"] if isinstance(tc, dict) and isinstance(tc.get("function"), dict) else {}
            if fn.get("name"):
                calls.append({"id": f"tc_{uuid4().hex[:8]}", "name": str(fn["name"]), "arguments": _tp.parse_json_args(fn.get("arguments"))})
    else:
        if isinstance((u := data.get("usage")), dict):
            det: dict[str, Any] = u["prompt_tokens_details"] if isinstance(u.get("prompt_tokens_details"), dict) else {}
            usage = {"prompt_tokens": int(u.get("prompt_tokens") or 0), "completion_tokens": int(u.get("completion_tokens") or 0), "cache_read_tokens": int(det.get("cached_tokens") or u.get("prompt_cache_hit_tokens") or 0)}
        raw_ch = data.get("choices")
        first = raw_ch[0] if isinstance(raw_ch, list) and raw_ch and isinstance(raw_ch[0], dict) else {}
        msg = first["message"] if isinstance(first.get("message"), dict) else {}
        assistant_content = msg.get("content")
        text, thought_chunks = message_text(assistant_content)
        thinking = str(msg.get("reasoning_content") or msg.get("reasoning") or thought_chunks)
        for tc in _bounded_blocks(msg.get("tool_calls")):
            if call := chat_tool_call(tc, provider):
                call["id"] = call["id"] or f"tc_{uuid4().hex[:8]}"
                calls.append(call)
    if len(calls) > _MAX_TOOL_CALLS or len(text) + len(thinking) > _MAX_RESPONSE_CHARS:
        raise ValueError("Agent response exceeded the output limit.")
    native = bool(calls)
    if allow_text_tool_calls and not calls and "<tool_call>" in text.lower():
        text, calls = parse_fallback_tool_calls(text)
    result = {"text": text.strip(), "thinking": thinking, "tool_calls": calls, "usage": usage}
    if native and provider != "anthropic":
        result["assistant_content"] = assistant_content
    return result


def _usage_tokens(value: object) -> int:
    return value if type(value) is int and value >= 0 else 0


def parse_responses_result(data: object, allowed_tools: set[str], *, max_calls: int = 4) -> dict[str, Any]:
    """Return normalized calls and their original Responses items for in-memory replay."""
    reply: dict[str, Any] = {"text": "", "thinking": "", "tool_calls": [], "usage": {}}
    if not isinstance(data, dict):
        return {**reply, "error": "The provider returned an invalid response."}
    usage = data.get("usage")
    if isinstance(usage, dict):
        details = usage.get("input_tokens_details", usage.get("prompt_tokens_details"))
        prompt_tokens = _usage_tokens(usage.get("input_tokens", usage.get("prompt_tokens")))
        output_tokens = max(_usage_tokens(usage.get("completion_tokens")), _usage_tokens(usage.get("total_tokens")) - prompt_tokens)
        reply["usage"] = {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": _usage_tokens(usage.get("output_tokens", output_tokens)),
            "cache_read_tokens": _usage_tokens(details.get("cached_tokens")) if isinstance(details, dict) else 0,
        }
    if data.get("status") == "incomplete":
        return {**reply, "error": "The provider stopped before completing this step. Try a shorter request."}
    output = data.get("output")
    if data.get("status") != "completed" or not isinstance(output, list) or len(output) > _MAX_TOOL_CALLS:
        return {**reply, "error": "The provider could not complete this step."}
    text, thought_parts, calls, call_ids = [], [], [], set()
    for item in output:
        if not isinstance(item, dict) or item.get("type") not in ("reasoning", "message", "function_call"):
            return {**reply, "error": "The provider returned an unexpected response item."}
        if item["type"] == "reasoning" and isinstance(summary := item.get("summary"), list):
            thought_parts.extend(str(p.get("text") or "") for p in summary if isinstance(p, dict) and p.get("text"))
        if item["type"] == "message":
            content = item.get("content")
            if item.get("role") != "assistant" or not isinstance(content, list):
                return {**reply, "error": "The provider returned an invalid assistant message."}
            text.extend(str(part.get("text") or part.get("refusal") or "") for part in content if isinstance(part, dict))
        if item["type"] == "function_call":
            name, call_id, raw_args = item.get("name"), item.get("call_id"), item.get("arguments")
            if not isinstance(name, str) or name not in allowed_tools or not isinstance(call_id, str) or not call_id or call_id in call_ids:
                return {**reply, "error": "The provider returned an invalid tool call."}
            try:
                arguments = json.loads(raw_args) if isinstance(raw_args, str) else None
            except ValueError:
                arguments = None
            if not isinstance(arguments, dict):
                return {**reply, "error": "The provider returned invalid tool arguments."}
            calls.append({"id": call_id, "name": name, "arguments": arguments})
            call_ids.add(call_id)
    answer = "".join(text).strip()
    if len(calls) > max_calls or len(answer) > _MAX_RESPONSE_CHARS:
        return {**reply, "error": "The provider response exceeded the output limit."}
    if not (calls or answer):
        return {**reply, "error": "The provider returned no answer for this step."}
    return {**reply, "text": answer, "thinking": "\n".join(thought_parts).strip(), "tool_calls": calls, **({"responses_items": output} if calls else {})}
