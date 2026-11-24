"""Multi-provider native tool-calling transport with automatic <tool_call> JSON fallback for local models."""

from __future__ import annotations

import asyncio
import json
import re
from typing import Any
from uuid import uuid4

import httpx

from core.audit_log import record_audit_event
from core.cancellation import check_cancelled
from core.contracts import TutorConfig
from core.model_routing import async_ollama_slot
from core.runtime import data_root, is_loopback_url
from features.tutor_agent import budget as _budget
from features.tutor_agent import providers as _prov

_FALLBACK_CALL_RE = re.compile(r"<tool_call>\s*(\{[\s\S]*?\})\s*</tool_call>", re.IGNORECASE)

def _parse_json_args(raw: object) -> dict[str, object]:
    if isinstance(raw, dict):
        return dict(raw)
    if isinstance(raw, str) and raw.strip().startswith("{"):
        try:
            obj = json.loads(raw)
            return dict(obj) if isinstance(obj, dict) else {}
        except ValueError:
            return {}
    return {}

def _to_anthropic_tools(tools: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = [{"name": str(fn["name"]), "description": str(fn.get("description") or ""), "input_schema": fn.get("parameters") or {"type": "object", "properties": {}}} for t in tools if isinstance((fn := t.get("function") if isinstance(t.get("function"), dict) else t), dict) and fn.get("name")]
    if out:
        out[-1]["cache_control"] = {"type": "ephemeral"}
    return out

def _to_anthropic_messages(messages: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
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
                blocks.append({"type": "tool_use", "id": str((tc.get("id") if isinstance(tc, dict) else "") or f"tc_{uuid4().hex[:8]}"), "name": str(fn.get("name") or ""), "input": _parse_json_args(fn.get("arguments"))})
            out.append({"role": "assistant", "content": blocks})
        else:
            out.append({"role": "assistant" if role == "assistant" else "user", "content": str(m.get("content") or "")})
    return sys_blocks, out

def parse_fallback_tool_calls(text: str) -> tuple[str, list[dict[str, Any]]]:
    """Extract inline <tool_call>{...}</tool_call> JSON invocations emitted by compact local models."""
    calls: list[dict[str, Any]] = []
    for m in _FALLBACK_CALL_RE.finditer(text or ""):
        obj = _parse_json_args(m.group(1))
        if str(obj.get("name") or "").strip():
            calls.append({"id": f"tc_{uuid4().hex[:8]}", "name": str(obj["name"]).strip(), "arguments": _parse_json_args(obj.get("arguments"))})
    return (_FALLBACK_CALL_RE.sub("", text or "").strip() if calls else (text or "")), calls

def _parse_response(provider: str, data: dict[str, Any]) -> dict[str, Any]:
    usage: dict[str, int] = {}
    calls: list[dict[str, Any]] = []
    text, thinking = "", ""
    if provider == _prov.ANTHROPIC_PROVIDER:
        if isinstance((u := data.get("usage")), dict):
            usage = {"prompt_tokens": int(u.get("input_tokens") or 0), "completion_tokens": int(u.get("output_tokens") or 0), "cache_read_tokens": int(u.get("cache_read_input_tokens") or 0)}
        raw_content = data.get("content")
        for blk in (raw_content if isinstance(raw_content, list) else []):
            if not isinstance(blk, dict):
                continue
            if blk.get("type") == "text":
                text += str(blk.get("text") or "")
            elif blk.get("type") == "thinking":
                thinking += str(blk.get("thinking") or "")
            elif blk.get("type") == "tool_use" and blk.get("name"):
                calls.append({"id": str(blk.get("id") or f"tc_{uuid4().hex[:8]}"), "name": str(blk["name"]), "arguments": _parse_json_args(blk.get("input"))})
    elif provider == _prov.OLLAMA_PROVIDER:
        raw_msg = data.get("message")
        msg: dict[str, Any] = raw_msg if isinstance(raw_msg, dict) else {}
        text, thinking = str(msg.get("content") or ""), str(msg.get("thinking") or "")
        usage = {"prompt_tokens": int(data.get("prompt_eval_count") or 0), "completion_tokens": int(data.get("eval_count") or 0), "cache_read_tokens": 0}
        raw_tcs = msg.get("tool_calls")
        for tc in (raw_tcs if isinstance(raw_tcs, list) else []):
            fn: dict[str, Any] = tc["function"] if isinstance(tc, dict) and isinstance(tc.get("function"), dict) else {}
            if fn.get("name"):
                calls.append({"id": f"tc_{uuid4().hex[:8]}", "name": str(fn["name"]), "arguments": _parse_json_args(fn.get("arguments"))})
    else:
        if isinstance((u := data.get("usage")), dict):
            raw_det = u.get("prompt_tokens_details")
            det: dict[str, Any] = raw_det if isinstance(raw_det, dict) else {}
            usage = {"prompt_tokens": int(u.get("prompt_tokens") or 0), "completion_tokens": int(u.get("completion_tokens") or 0), "cache_read_tokens": int(det.get("cached_tokens") or u.get("prompt_cache_hit_tokens") or 0)}
        raw_ch = data.get("choices")
        first = raw_ch[0] if isinstance(raw_ch, list) and raw_ch and isinstance(raw_ch[0], dict) else {}
        raw_m = first.get("message")
        msg = raw_m if isinstance(raw_m, dict) else {}
        text, thinking = str(msg.get("content") or ""), str(msg.get("reasoning_content") or msg.get("reasoning") or "")
        raw_tcs = msg.get("tool_calls")
        for tc in (raw_tcs if isinstance(raw_tcs, list) else []):
            fn = tc["function"] if isinstance(tc, dict) and isinstance(tc.get("function"), dict) else {}
            if fn.get("name"):
                calls.append({"id": str((tc.get("id") if isinstance(tc, dict) else "") or f"tc_{uuid4().hex[:8]}"), "name": str(fn["name"]), "arguments": _parse_json_args(fn.get("arguments"))})
    if not calls and "<tool_call>" in text.lower():
        text, calls = parse_fallback_tool_calls(text)
    return {"text": text.strip(), "thinking": thinking.strip(), "tool_calls": calls, "usage": usage}

async def call_model_with_tools(messages: list[dict[str, Any]], tools: list[dict[str, Any]], config: TutorConfig, *, temperature: float = 0.2, max_tokens: int = 2048) -> dict[str, Any]:
    """Invoke configured local/cloud model with native tool schemas + automatic JSON fallback."""
    check_cancelled()
    est_tokens, cost = _budget.estimate_usage(str(messages), output_tokens=max_tokens, provider=config.provider)
    if denied := _budget.check_and_record_budget(config.provider, est_tokens, config.daily_cloud_request_limit, config.daily_budget_usd_limit, cost):
        raise ValueError(denied)
    async with async_ollama_slot(config.provider, config.model):
        url, model, api_key = await asyncio.to_thread(_prov.resolve_endpoint, config) if config.provider == _prov.BUILTIN_PROVIDER else _prov.resolve_endpoint(config)
        headers: dict[str, str] = {}
        if config.provider == _prov.ANTHROPIC_PROVIDER:
            sys_blocks, ant_msgs = _to_anthropic_messages(messages)
            body: dict[str, Any] = {"model": model, "max_tokens": max_tokens, "temperature": temperature, "system": sys_blocks, "messages": ant_msgs, "tools": _to_anthropic_tools(tools)}
            headers, timeout = {"x-api-key": api_key or "", "anthropic-version": _prov.ANTHROPIC_VERSION}, _prov.REQUEST_TIMEOUT_SECONDS
        elif config.provider == _prov.OLLAMA_PROVIDER:
            body, timeout = {"model": model, "messages": messages, "tools": tools, "stream": False, "keep_alive": "90s", "options": {"temperature": temperature, "num_predict": max_tokens}}, _prov.OLLAMA_TIMEOUT_SECONDS
        else:
            body = {"model": model, "messages": messages, "tools": tools, "tool_choice": "auto", "stream": False, "max_tokens": max_tokens}
            if config.provider == _prov.BUILTIN_PROVIDER:
                body["cache_prompt"] = True
            if _prov.supports_temperature(config.provider, model):
                body["temperature"] = temperature
            if api_key:
                headers = {"Authorization": f"Bearer {api_key}"}
            timeout = _prov.OLLAMA_TIMEOUT_SECONDS if config.provider == _prov.BUILTIN_PROVIDER else _prov.REQUEST_TIMEOUT_SECONDS
        async with httpx.AsyncClient(timeout=timeout, trust_env=not is_loopback_url(url), follow_redirects=False) as client:
            resp = await client.post(url, json=body, headers=headers)
        if resp.status_code >= 400:
            _budget.reconcile_budget(config.provider, est_tokens, cost, 0, 0.0, refund_request=True)
            raise ValueError(f"AI provider returned HTTP {resp.status_code} during agent step.")
        parsed = _parse_response(config.provider, resp.json())
        u: dict[str, Any] = parsed["usage"] if isinstance(parsed.get("usage"), dict) else {}
        in_t, out_t = int(u.get("prompt_tokens") or est_tokens), int(u.get("completion_tokens") or 128)
        _budget.reconcile_budget(config.provider, est_tokens, cost, in_t + out_t, _budget.estimate_tokens_cost(in_t, out_t, config.provider))
        record_audit_event(data_root(), "harness_step", provider=config.provider, model=model, external_egress=config.provider not in {_prov.BUILTIN_PROVIDER, _prov.OLLAMA_PROVIDER} and not is_loopback_url(url), detail=f"tools={len(parsed['tool_calls'])}, cache={int(u.get('cache_read_tokens') or 0)}")
        return parsed
