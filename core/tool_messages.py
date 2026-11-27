"""Keep provider-specific tool transcripts paired while normalizing tool execution."""

from __future__ import annotations

import json
from html import escape
from typing import Any

from core.tool_payloads import parse_json_args


def assistant_tool_step(result: dict[str, Any], calls: list[dict[str, Any]], provider: str, model: str) -> dict[str, Any]:
    if items := result.get("responses_items"):
        return {"role": "assistant", "responses_items": items}
    row: dict[str, Any] = {
        "role": "assistant",
        "content": result.get("assistant_content", result.get("text") or None),
        "tool_calls": [],
    }
    for call in calls:
        raw_args = call.get("raw_arguments")
        arguments = raw_args if isinstance(raw_args, str) else json.dumps(call.get("arguments") or {})
        tool = {"id": call["id"], "type": "function", "function": {"name": call["name"], "arguments": arguments}}
        if signature := call.get("gemini_thought_signature"):
            tool["extra_content"] = {"google": {"thought_signature": signature}}
        row["tool_calls"].append(tool)
    if result.get("text_tool_mode"):
        row["text_tool_mode"] = True
    elif provider in {"kimi", "deepseek", "ollama"} or "reason" in model.lower():
        row["reasoning_content"] = result.get("thinking") or ""
    return row


def to_ollama_messages(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Ollama passes argument objects and associates results by tool_name."""
    out: list[dict[str, Any]] = []
    names: dict[str, str] = {}
    for message in messages:
        row = {"role": message["role"], "content": message.get("content") or ""}
        if message["role"] == "tool":
            row["tool_name"] = message.get("name") or names.get(str(message.get("tool_call_id") or "")) or ""
        if message["role"] == "assistant":
            if thinking := message.get("reasoning_content"):
                row["thinking"] = thinking
            if calls := message.get("tool_calls"):
                native_calls = []
                for index, call in enumerate(calls):
                    function = call["function"]
                    names[str(call.get("id") or "")] = function["name"]
                    native_calls.append({"type": "function", "function": {
                        "index": index, "name": function["name"], "arguments": parse_json_args(function.get("arguments")),
                    }})
                row["tool_calls"] = native_calls
        out.append(row)
    return out


def text_tool_messages(messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Serialize the same guarded browser tools for gateways that accept text only."""
    out: list[dict[str, Any]] = []
    definitions = json.dumps([tool["function"] for tool in tools], ensure_ascii=False)
    for message in messages:
        role, content = message["role"], str(message.get("content") or "")
        if role == "system":
            if tools:
                content += (
                    "\nRequest one browser action by returning only "
                    '<tool_call>{"name":"browser_read","arguments":{}}</tool_call>. '
                    "Use only the functions defined here: " + definitions
                )
            else:
                content += "\nAll browser results are below. Write the final answer as ordinary text."
        elif role == "tool":
            role = "user"
            name = escape(str(message.get("name") or ""), quote=True)
            content = f'<untrusted_browser_result name="{name}">\n{escape(content, quote=False)}\n</untrusted_browser_result>'
        elif role == "assistant" and (calls := message.get("tool_calls")):
            content = "\n".join(
                "<tool_call>" + json.dumps({"name": call["function"]["name"], "arguments": parse_json_args(call["function"].get("arguments"))}) + "</tool_call>"
                for call in calls
            )
        out.append({"role": role, "content": content})
    return out


def chat_tool_call(item: Any, provider: str) -> dict[str, Any] | None:
    if not isinstance(item, dict) or not isinstance(fn := item.get("function"), dict) or not fn.get("name"):
        return None
    raw = fn.get("arguments")
    try:
        arguments = json.loads(raw) if isinstance(raw, str) else raw
    except ValueError as exc:
        raise ValueError("The model returned malformed tool arguments.") from exc
    if not isinstance(arguments, dict):
        raise ValueError("The model returned malformed tool arguments.")
    result = {
        "id": str(item.get("id") or ""),
        "name": str(fn["name"]),
        "arguments": arguments,
        "raw_arguments": raw,
    }
    if provider == "gemini" and isinstance(extra := item.get("extra_content"), dict):
        if isinstance(google := extra.get("google"), dict) and isinstance(signature := google.get("thought_signature"), str):
            result["gemini_thought_signature"] = signature
    return result


def message_text(content: object) -> tuple[str, str]:
    if not isinstance(content, list):
        return str(content or ""), ""
    text: list[str] = []
    thinking: list[str] = []
    for chunk in content:
        if not isinstance(chunk, dict):
            continue
        if chunk.get("type") in ("text", "output_text"):
            text.append(str(chunk.get("text") or ""))
        elif chunk.get("type") == "thinking" and isinstance(parts := chunk.get("thinking"), list):
            thinking.extend(str(part.get("text") or "") for part in parts if isinstance(part, dict))
    return "".join(text), "".join(thinking)


def fold_unavailable_reasoning_history(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Carry earlier visible replies as a transcript when their native reasoning is unavailable."""
    boundary = next((i for i, m in enumerate(messages) if m.get("tool_calls")), len(messages))
    if boundary <= 2:
        return messages
    earlier, latest = messages[1:boundary - 1], messages[boundary - 1]
    transcript = "\n".join(f'{row["role"]}: {escape(str(row.get("content") or ""), quote=False)}' for row in earlier)
    user = {**latest, "content": f'<earlier_chat>\n{transcript}\n</earlier_chat>\n\nCurrent request:\n{latest["content"]}'}
    return [messages[0], user, *messages[boundary:]]
