"""Protocol-specific response text and SSE stream-frame parsers for the 4 wire adapters."""

from __future__ import annotations

from typing import Any

from core.tool_messages import message_text


def parse_ollama_text(data: object) -> str:
    msg = data.get("message") if isinstance(data, dict) else None
    if not isinstance(msg, dict):
        raise ValueError("Empty Ollama response")
    return str(msg.get("content") or "")


def parse_ollama_stream(payload: dict[str, Any]) -> tuple[str, str, dict[str, int]]:
    usage: dict[str, int] = {}
    msg = payload.get("message")
    content = str(msg.get("content") or "") if isinstance(msg, dict) else ""
    thinking = str(msg.get("thinking") or "") if isinstance(msg, dict) else ""
    if isinstance(payload.get("prompt_eval_count"), int):
        usage["prompt_tokens"] = int(payload["prompt_eval_count"])
    if isinstance(payload.get("eval_count"), int):
        usage["completion_tokens"] = int(payload["eval_count"])
    return content, thinking, usage


def extract_anthropic_text(payload: object) -> str:
    """Extract the first text block from an Anthropic Messages API response payload."""
    blocks = payload.get("content") if isinstance(payload, dict) else None
    if not isinstance(blocks, list) or not blocks:
        raise ValueError("Empty Anthropic response")
    for block in blocks:
        if isinstance(block, dict) and block.get("type") == "text" and isinstance(block.get("text"), str):
            return block["text"]
    for block in blocks:
        if isinstance(block, dict) and isinstance(block.get("text"), str):
            return block["text"]
    raise ValueError("No text block in Anthropic response")


def parse_anthropic_stream(payload: dict[str, Any]) -> tuple[str, str, dict[str, int]]:
    usage, ev_type = {}, payload.get("type")
    if ev_type == "content_block_delta" and isinstance((delta := payload.get("delta")), dict):
        if delta.get("type") == "text_delta":
            return str(delta.get("text") or ""), "", usage
        if delta.get("type") == "thinking_delta":
            return "", str(delta.get("thinking") or ""), usage
    elif ev_type == "message_start" and isinstance((msg_obj := payload.get("message")), dict) and isinstance((u := msg_obj.get("usage")), dict):
        if isinstance(u.get("input_tokens"), int):
            usage["prompt_tokens"] = int(u["input_tokens"])
        if isinstance(u.get("cache_read_input_tokens"), int):
            usage["cache_read_tokens"] = int(u["cache_read_input_tokens"])
    elif ev_type == "message_delta" and isinstance((u := payload.get("usage")), dict) and isinstance(u.get("output_tokens"), int):
        usage["completion_tokens"] = int(u["output_tokens"])
    return "", "", usage


def parse_openai_text(data: object) -> str:
    choices = data.get("choices") if isinstance(data, dict) else None
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        raise ValueError("Empty provider choices")
    return message_text(choices[0]["message"].get("content"))[0]


def parse_openai_stream(payload: dict[str, Any]) -> tuple[str, str, dict[str, int]]:
    usage: dict[str, int] = {}
    if isinstance((u := payload.get("usage")), dict):
        if isinstance(u.get("prompt_tokens"), int):
            usage["prompt_tokens"] = int(u["prompt_tokens"])
        if isinstance(u.get("completion_tokens"), int):
            usage["completion_tokens"] = int(u["completion_tokens"])
        if isinstance((det := u.get("prompt_tokens_details")), dict) and isinstance(det.get("cached_tokens"), int):
            usage["cache_read_tokens"] = int(det["cached_tokens"])
        elif isinstance(u.get("prompt_cache_hit_tokens"), int):
            usage["cache_read_tokens"] = int(u["prompt_cache_hit_tokens"])
    if isinstance((tim := payload.get("timings")), dict) and isinstance(tim.get("cache_n"), int):
        usage["cache_read_tokens"] = int(tim["cache_n"])
    choices = payload.get("choices")
    if isinstance(choices, list) and choices and isinstance(choices[0], dict) and isinstance((delta := choices[0].get("delta")), dict):
        content, chunk_think = message_text(delta.get("content"))
        return content, str(delta.get("reasoning_content") or delta.get("reasoning") or "") or chunk_think, usage
    return "", "", usage
