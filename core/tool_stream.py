"""Streaming token + thinking + native tool-call accumulator for all 4 wire protocols."""

from __future__ import annotations

import json
from typing import Any

from core import provider_caps as _pc
from core.net_security import scrub_secrets
from core.provider_http import extract_responses_stream_chunk
from core.tool_messages import message_text

_MAX_STREAM_CHARS = 131_072
_MAX_TOOL_SLOTS = 32


def new_stream_state(protocol: _pc.WireProtocol, provider: str) -> dict[str, Any]:
    """Create a fresh bounded accumulator state for one streamed tool-capable model step."""
    return {
        "protocol": protocol, "provider": provider, "text": [], "thinking": [], "raw_blocks": [],
        "tool_slots": {}, "ollama_calls": [], "usage": {}, "completed_response": None,
        "responses_items": [], "chars": 0, "has_tool_call": False,
    }


def _extract_error(payload: dict[str, Any]) -> str:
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


def _merge_openai_tool_deltas(state: dict[str, Any], raw_tcs: object) -> None:
    if not isinstance(raw_tcs, list):
        return
    slots: dict[int, dict[str, Any]] = state["tool_slots"]
    for item in raw_tcs:
        if not isinstance(item, dict):
            continue
        idx = int(item["index"]) if type(item.get("index")) is int else len(slots)
        if idx not in slots and len(slots) >= _MAX_TOOL_SLOTS:
            raise ValueError("Model returned too many tool calls.")
        slot = slots.setdefault(idx, {"id": "", "type": "function", "function": {"name": "", "arguments": ""}})
        if item.get("id"):
            slot["id"] = str(item["id"])
        if isinstance(fn := item.get("function"), dict):
            slot["function"]["name"] += str(fn.get("name") or "")
            if isinstance(fn.get("arguments"), str):
                slot["function"]["arguments"] += fn["arguments"]
        if isinstance(extra := item.get("extra_content"), dict):
            slot["extra_content"] = extra
        state["has_tool_call"] = True


def _feed_anthropic(state: dict[str, Any], payload: dict[str, Any]) -> tuple[str, str]:
    ev = payload.get("type")
    if ev == "content_block_start" and isinstance(blk := payload.get("content_block"), dict) and blk.get("type") == "tool_use":
        if len(state["tool_slots"]) >= _MAX_TOOL_SLOTS:
            raise ValueError("Model returned too many tool calls.")
        state["tool_slots"][int(payload.get("index") or len(state["tool_slots"]))] = {"id": str(blk.get("id") or ""), "name": str(blk.get("name") or ""), "parts": []}
        state["has_tool_call"] = True
    elif ev == "content_block_delta" and isinstance(delta := payload.get("delta"), dict):
        dt = delta.get("type")
        if dt == "text_delta":
            return str(delta.get("text") or ""), ""
        if dt == "thinking_delta":
            return "", str(delta.get("thinking") or "")
        if dt == "input_json_delta" and (slot := state["tool_slots"].get(int(payload.get("index") or 0))):
            slot["parts"].append(str(delta.get("partial_json") or ""))
    elif ev == "message_start" and isinstance(msg := payload.get("message"), dict) and isinstance(u := msg.get("usage"), dict):
        state["usage"].update({k: int(u[k]) for k in ("input_tokens", "cache_read_input_tokens") if isinstance(u.get(k), int)})
    elif ev == "message_delta" and isinstance(u := payload.get("usage"), dict) and isinstance(u.get("output_tokens"), int):
        state["usage"]["output_tokens"] = int(u["output_tokens"])
    return "", ""


def feed_stream_frame(state: dict[str, Any], payload: dict[str, Any]) -> tuple[str, str]:
    """Consume one decoded SSE/NDJSON frame, returning live (content_delta, thinking_delta)."""
    if err := _extract_error(payload):
        raise ValueError(err)
    proto, content, thinking = str(state["protocol"]), "", ""
    if proto == "responses" or str(payload.get("type") or "").startswith("response."):
        ev, item = str(payload.get("type") or ""), payload.get("item")
        if ev == "response.function_call_arguments.delta" or (ev in {"response.output_item.added", "response.output_item.done"} and isinstance(item, dict) and item.get("type") == "function_call"):
            state["has_tool_call"] = True
        if ev == "response.output_item.done" and isinstance(item, dict) and len(state["responses_items"]) < _MAX_TOOL_SLOTS + 8:
            state["responses_items"].append(item)
        if ev in {"response.completed", "response.done"} and isinstance(resp := payload.get("response"), dict):
            state["completed_response"] = resp
        content, thinking, usage = extract_responses_stream_chunk(payload)
        state["usage"].update(usage)
    elif proto == "anthropic":
        content, thinking = _feed_anthropic(state, payload)
    elif proto == "ollama":
        msg = raw_m if isinstance(raw_m := payload.get("message"), dict) else {}
        content, thinking = str(msg.get("content") or ""), str(msg.get("thinking") or "")
        if isinstance(tcs := msg.get("tool_calls"), list) and tcs:
            state["ollama_calls"].extend(tcs[:_MAX_TOOL_SLOTS])
            state["has_tool_call"] = True
        state["usage"].update({k: int(payload[k]) for k in ("prompt_eval_count", "eval_count") if isinstance(payload.get(k), int)})
    else:
        if isinstance(u := payload.get("usage"), dict):
            state["usage"].update(u)
        choices = payload.get("choices")
        if isinstance(choices, list) and choices and isinstance(choices[0], dict) and isinstance(delta := choices[0].get("delta"), dict):
            if isinstance(raw_c := delta.get("content"), list):
                state["raw_blocks"].extend(raw_c)
            content, chunk_think = message_text(raw_c)
            thinking = str(delta.get("reasoning_content") or delta.get("reasoning") or "") or chunk_think
            _merge_openai_tool_deltas(state, delta.get("tool_calls"))
    state["chars"] += len(content) + len(thinking)
    if state["chars"] > _MAX_STREAM_CHARS:
        raise ValueError("Agent response exceeded the output limit.")
    if content:
        state["text"].append(content)
    if thinking:
        state["thinking"].append(thinking)
    return content, thinking


def _parse_json_obj(raw: str) -> dict[str, Any]:
    try:
        val = json.loads(raw.strip() or "{}")
    except ValueError:
        return {}
    return val if isinstance(val, dict) else {}


def build_final_payload(state: dict[str, Any]) -> dict[str, Any]:
    """Assemble the canonical provider JSON object for unified response/tool parsing."""
    proto, text, thinking = str(state["protocol"]), "".join(state["text"]), "".join(state["thinking"])
    if proto == "responses":
        if isinstance(comp := state.get("completed_response"), dict):
            return comp
        return {"status": "completed", "output": state["responses_items"] or ([{"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": text}]}] if text else []), "usage": state["usage"]}
    if proto == "anthropic":
        blocks = [*([{"type": "thinking", "thinking": thinking}] if thinking else []), *([{"type": "text", "text": text}] if text else []), *({"type": "tool_use", "id": s["id"], "name": s["name"], "input": _parse_json_obj("".join(s["parts"]))} for s in (state["tool_slots"][i] for i in sorted(state["tool_slots"])))]
        return {"content": blocks, "usage": state["usage"]}
    if proto == "ollama":
        omsg: dict[str, Any] = {"role": "assistant", "content": text, "thinking": thinking, **({"tool_calls": state["ollama_calls"]} if state["ollama_calls"] else {})}
        return {"message": omsg, **state["usage"]}
    tcs = [state["tool_slots"][idx] for idx in sorted(state["tool_slots"])]
    msg: dict[str, Any] = {"role": "assistant", "content": state["raw_blocks"] or text, **({"tool_calls": tcs} if tcs else {}), **({"reasoning_content": thinking} if thinking else {})}
    return {"choices": [{"message": msg}], "usage": state["usage"]}
