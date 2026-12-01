"""Polymorphic 4-protocol wire adapters (Ollama, Anthropic, Responses, OpenAI-Chat) shared by all callers."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any, Literal, TypedDict

from core import provider_caps as _pc
from core import provider_http as _ph
from core import provider_parsers as _pp
from core import tool_payloads as _tp
from core.provider_parsers import extract_anthropic_text as extract_anthropic_text
from core.tool_messages import to_ollama_messages

WireMode = Literal["stream", "json", "tools"]


class WireRequest(TypedDict):
    url: str
    body: dict[str, Any]
    headers: dict[str, str]
    timeout: float
    protocol: _pc.WireProtocol


class WireAdapter(TypedDict):
    build: Callable[..., WireRequest]
    parse_text: Callable[[object], str]
    parse_stream: Callable[[dict[str, Any]], tuple[str, str, dict[str, int]]]


def _ollama_build(mode: WireMode, *, url: str, provider: str, model: str, api_key: str | None, messages: list[dict[str, Any]], temperature: float, max_tokens: int, effort: str | None, tools: list[dict[str, Any]], is_browser: bool, json_schema: dict[str, Any] | None, stream: bool) -> WireRequest:
    msgs = to_ollama_messages(messages) if mode == "tools" else messages
    is_stream = mode == "stream" or stream
    body: dict[str, Any] = {"model": model, "messages": msgs, "stream": is_stream, "keep_alive": "60s" if is_stream and effort == "low" else "90s", "options": {"temperature": temperature, "num_predict": max_tokens}}
    if mode == "json" and json_schema is not None:
        body["format"] = json_schema
    if mode == "tools" and tools:
        body["tools"] = tools
    return {"url": url, "body": body, "headers": {}, "timeout": 90.0, "protocol": "ollama"}


def _anthropic_build(mode: WireMode, *, url: str, provider: str, model: str, api_key: str | None, messages: list[dict[str, Any]], temperature: float, max_tokens: int, effort: str | None, tools: list[dict[str, Any]], is_browser: bool, json_schema: dict[str, Any] | None, stream: bool) -> WireRequest:
    caps = _pc.resolve_model_caps(provider, model)
    headers = {"x-api-key": api_key or "", "anthropic-version": _pc.ANTHROPIC_VERSION}
    if mode == "tools":
        sys_blocks, ant_msgs = _tp.to_anthropic_messages(messages)
        body: dict[str, Any] = {"model": model, "max_tokens": max_tokens, "messages": ant_msgs, **({"stream": True} if stream else {}), **({"system": sys_blocks} if sys_blocks else {}), **({"temperature": temperature} if not is_browser and caps["supports_temperature"] else {}), **({"tools": _tp.to_anthropic_tools(tools)} if tools else {})}
        return {"url": url, "body": body, "headers": headers, "timeout": 30.0, "protocol": "anthropic"}
    sys_text = "\n\n".join(str(m["content"]) for m in messages if m.get("role") == "system" and m.get("content"))
    body = {"model": model, "max_tokens": max_tokens, "messages": _ph.normalize_anthropic_chat_messages(messages), **({"temperature": temperature} if caps["supports_temperature"] else {})}
    if mode == "stream":
        body["stream"] = True
        if sys_text:
            body["system"] = [{"type": "text", "text": sys_text, "cache_control": {"type": "ephemeral"}}]
    else:
        body["system"] = f"{sys_text}\nJSON Schema: {json.dumps(json_schema)}" if json_schema is not None else sys_text
    return {"url": url, "body": body, "headers": headers, "timeout": 30.0, "protocol": "anthropic"}


def _responses_build(mode: WireMode, *, url: str, provider: str, model: str, api_key: str | None, messages: list[dict[str, Any]], temperature: float, max_tokens: int, effort: str | None, tools: list[dict[str, Any]], is_browser: bool, json_schema: dict[str, Any] | None, stream: bool) -> WireRequest:
    if provider not in _pc.RESPONSES_URLS:
        raise ValueError("The selected provider has no configured Responses endpoint.")
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    if mode == "tools":
        eff = _pc.normalize_reasoning_effort(provider, model, effort, default_if_required=True) or "low"
        body = _ph.responses_tool_payload(model, messages, tools, max_tokens, eff)
        if stream:
            body["stream"] = True
    else:
        body = _ph.responses_chat_payload(provider, model, messages, max_tokens, effort, stream=(mode == "stream"), json_object=(mode == "json"))
    return {"url": _pc.RESPONSES_URLS[provider], "body": body, "headers": headers, "timeout": 30.0, "protocol": "responses"}


def _openai_build(mode: WireMode, *, url: str, provider: str, model: str, api_key: str | None, messages: list[dict[str, Any]], temperature: float, max_tokens: int, effort: str | None, tools: list[dict[str, Any]], is_browser: bool, json_schema: dict[str, Any] | None, stream: bool) -> WireRequest:
    caps = _pc.resolve_model_caps(provider, model)
    limit_key = caps["max_tokens_key"]
    is_stream = mode == "stream" or stream
    cap = max(max_tokens, 4096) if (mode == "stream" and limit_key == "max_completion_tokens") else (1536 if mode == "json" and provider == "builtin" else max_tokens)
    msgs = _tp.sanitize_openai_messages(messages, provider, model) if mode == "tools" else messages
    body: dict[str, Any] = {"model": model, "messages": msgs, limit_key: cap, **({"stream": is_stream} if mode != "json" else {"response_format": {"type": "json_object"}}), **({"stream_options": {"include_usage": True}} if is_stream and caps["stream_usage_opt"] else {}), **({"tools": tools, "tool_choice": "auto"} if mode == "tools" and tools else {}), **({"cache_prompt": True} if caps["cache_prompt"] else {}), **({"temperature": temperature} if caps["supports_temperature"] else {})}
    req_def = caps["default_effort_required"] or (is_browser and provider == "deepseek")
    if norm_eff := _pc.normalize_reasoning_effort(provider, model, effort, default_if_required=req_def):
        body["reasoning_effort"] = norm_eff
    spec = _pc.PROVIDER_REGISTRY.get(provider)  # type: ignore[arg-type]
    return {"url": url, "body": body, "headers": ({"Authorization": f"Bearer {api_key}"} if api_key else {}), "timeout": spec["timeout"] if spec else 30.0, "protocol": "openai_chat"}


ADAPTERS: dict[_pc.WireProtocol, WireAdapter] = {
    "ollama": {"build": _ollama_build, "parse_text": _pp.parse_ollama_text, "parse_stream": _pp.parse_ollama_stream},
    "anthropic": {"build": _anthropic_build, "parse_text": _pp.extract_anthropic_text, "parse_stream": _pp.parse_anthropic_stream},
    "responses": {"build": _responses_build, "parse_text": _ph.extract_responses_text, "parse_stream": _ph.extract_responses_stream_chunk},
    "openai_chat": {"build": _openai_build, "parse_text": _pp.parse_openai_text, "parse_stream": _pp.parse_openai_stream},
}


def protocol_for(provider: str, model: str, *, use_responses: bool | None = None) -> _pc.WireProtocol:
    if use_responses is True:
        return "responses"
    proto = _pc.resolve_model_caps(provider, model)["protocol"]
    return "openai_chat" if (use_responses is False and proto == "responses") else proto


def build_wire_request(mode: WireMode, *, url: str, provider: str, model: str, api_key: str | None, messages: list[dict[str, Any]], temperature: float, max_tokens: int, effort: str | None = None, tools: list[dict[str, Any]] | None = None, is_browser: bool = False, json_schema: dict[str, Any] | None = None, use_responses: bool | None = None, stream: bool = False) -> WireRequest:
    proto = protocol_for(provider, model, use_responses=use_responses)
    return ADAPTERS[proto]["build"](mode, url=url, provider=provider, model=model, api_key=api_key, messages=messages, temperature=temperature, max_tokens=max_tokens, effort=effort, tools=tools or [], is_browser=is_browser, json_schema=json_schema, stream=stream)


def parse_wire_text(protocol: _pc.WireProtocol, data: object) -> str:
    return ADAPTERS[protocol]["parse_text"](data)


def parse_wire_stream_frame(provider: str, payload: dict[str, Any]) -> tuple[str, str, dict[str, int]]:
    if str(payload.get("type") or "").startswith("response."):
        return ADAPTERS["responses"]["parse_stream"](payload)
    spec = _pc.PROVIDER_REGISTRY.get(provider)  # type: ignore[arg-type]
    return ADAPTERS[spec["protocol"] if spec else "openai_chat"]["parse_stream"](payload)
