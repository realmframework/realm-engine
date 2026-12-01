"""Multi-provider native tool-calling transport (streaming + non-streaming) with local JSON fallback."""

from __future__ import annotations

import asyncio
import json
from collections.abc import Awaitable, Callable
from typing import Any

import httpx

from core import custom_endpoint as _ce
from core import http_body as _hb
from core import provider_adapters as _pa
from core import provider_caps as _pc
from core import tool_payloads as _tp
from core import tool_stream as _ts
from core.audit_log import record_audit_event
from core.browser_provider import is_tool_schema_unsupported
from core.cancellation import attach_current_task, check_cancelled
from core.contracts import TutorConfig
from core.model_routing import async_ollama_slot
from core.runtime import data_root, is_loopback_url
from features.tutor_agent import budget as _budget
from features.tutor_agent import providers as _prov
from features.tutor_agent import tool_results as _tr

_ORIG_ASYNC_CLIENT = httpx.AsyncClient
_to_anthropic_tools = _tp.to_anthropic_tools
parse_fallback_tool_calls = _tr.parse_fallback_tool_calls
DeltaCallback = Callable[[str, str], Awaitable[None]]


async def _sleep_cancellable(delay: float) -> None:
    steps = max(1, int(delay / 0.25))
    for _ in range(steps):
        check_cancelled()
        await asyncio.sleep(delay / steps)

async def _read_bytes(resp: httpx.Response, limit: int, *, strict: bool = False) -> bytes:
    buf = bytearray()
    async for chunk in _hb.aiter_raw(resp):
        if strict and len(buf) + len(chunk) > limit:
            raise httpx.DecodingError("Response exceeded the configured size limit.")
        buf.extend(chunk[: max(0, limit - len(buf))])
        if not strict and len(buf) >= limit:
            break
    return bytes(buf)

def _handle_http_error(resp: httpx.Response, config: TutorConfig, tools: list[dict[str, Any]], is_browser: bool, est_tokens: int, cost: float) -> bool:
    _budget.reconcile_budget(config.provider, est_tokens, cost, 0, 0.0, refund_request=True)
    if (is_browser or config.provider in _pc.LOCAL_TEXT_TOOL_PROVIDERS) and tools and is_tool_schema_unsupported(resp):
        return True
    raise ValueError(f"AI provider returned HTTP {resp.status_code} during agent step{_tp.extract_provider_error_detail(resp)}.")

async def _read_stream_or_json(response: httpx.Response, proto: _pc.WireProtocol, provider: str, on_delta: DeltaCallback) -> tuple[dict[str, Any], bool, bool]:
    ctype = (response.headers.get("content-type") or "").lower()
    if "application/json" in ctype and "ndjson" not in ctype:
        return json.loads((await _read_bytes(response, _hb.MAX_JSON_RESPONSE, strict=True)).decode("utf-8", errors="replace")), False, False
    state, st_text, st_think = _ts.new_stream_state(proto, provider), False, False
    async for raw_line in _hb.lines_capped(response, timeout=180.0):
        check_cancelled()
        if not (line := raw_line.strip()):
            continue
        if provider != _prov.OLLAMA_PROVIDER:
            if not line.startswith("data:") or not (line := line[5:].strip()):
                continue
            if line == "[DONE]":
                break
        try:
            frame = json.loads(line)
        except ValueError:
            continue
        if not isinstance(frame, dict):
            continue
        text_d, think_d = _ts.feed_stream_frame(state, frame)
        if think_d:
            st_think = True
            await on_delta("thinking", think_d)
        if text_d and not state["has_tool_call"]:
            st_text = True
            await on_delta("token", text_d)
        if provider == _prov.OLLAMA_PROVIDER and frame.get("done"):
            break
    return _ts.build_final_payload(state), st_text, st_think

async def _execute_request(
    client: httpx.AsyncClient, req_url: str, req: _pa.WireRequest, headers: dict[str, str], post_kw: dict[str, Any],
    *, config: TutorConfig, tools: list[dict[str, Any]], is_browser: bool, may_send: Callable[[], bool] | None,
    est_tokens: int, cost: float, on_delta: DeltaCallback | None,
) -> tuple[dict[str, Any] | None, bool, bool, bool]:
    for attempt in range(4):
        check_cancelled()
        if may_send is not None and not may_send():
            _budget.reconcile_budget(config.provider, est_tokens, cost, 0, 0.0, refund_request=True)
            raise ValueError("Browser access changed while the request was running.")
        if on_delta is None:
            resp = await _hb.post_capped(client, req_url, json=req["body"], headers=headers, **post_kw)
            if attempt < 3 and (delay := _tp.retry_delay_for_status(resp, attempt)) is not None:
                await _sleep_cancellable(delay)
                continue
            return (None, False, False, _handle_http_error(resp, config, tools, is_browser, est_tokens, cost)) if resp.status_code >= 400 else (resp.json(), False, False, False)
        async with client.stream("POST", req_url, json=req["body"], headers=_hb.identity_headers(headers), **post_kw) as resp:
            if attempt < 3 and (delay := _tp.retry_delay_for_status(resp, attempt)) is not None:
                await _sleep_cancellable(delay)
                continue
            if resp.status_code >= 400:
                fake = httpx.Response(resp.status_code, headers=resp.headers, content=await _read_bytes(resp, 4096), request=resp.request)
                return None, False, False, _handle_http_error(fake, config, tools, is_browser, est_tokens, cost)
            data, st_text, st_think = await _read_stream_or_json(resp, req["protocol"], config.provider, on_delta)
            return data, st_text, st_think, False
    raise ValueError("AI provider did not return a response.")


async def call_model_with_tools(messages: list[dict[str, Any]], tools: list[dict[str, Any]], config: TutorConfig, *, temperature: float = 0.2, max_tokens: int = 2048, use_responses: bool | None = None, may_send: Callable[[], bool] | None = None, allow_text_tool_calls: bool = False, on_delta: DeltaCallback | None = None) -> dict[str, Any]:
    """Invoke configured local/cloud model through the unified wire adapters (streaming or non-streaming)."""
    check_cancelled()
    if may_send is not None and not may_send():
        raise ValueError("Browser access changed while the request was running.")
    use_resp = _pa.protocol_for(config.provider, config.model, use_responses=use_responses) == "responses"
    if use_resp and config.provider not in _pc.RESPONSES_URLS:
        raise ValueError("The selected provider has no configured Responses endpoint.")
    is_browser = may_send is not None
    est_tokens, cost = _budget.estimate_usage(str((messages, tools)) if is_browser or use_resp else str(messages), output_tokens=max_tokens, provider=config.provider, output_cap=max_tokens if is_browser or use_resp else 512)
    if denied := _budget.check_and_record_budget(config.provider, est_tokens, config.daily_cloud_request_limit, config.daily_budget_usd_limit, cost):
        raise ValueError(denied)
    async with async_ollama_slot(config.provider, config.model):
        url, model, api_key = await asyncio.to_thread(_prov.resolve_endpoint, config) if config.provider == _prov.BUILTIN_PROVIDER else _prov.resolve_endpoint(config)
        req = _pa.build_wire_request("tools", url=url, provider=config.provider, model=model, api_key=api_key, messages=messages, temperature=temperature, max_tokens=max_tokens, effort=config.reasoning_effort, tools=tools, is_browser=is_browser, use_responses=use_responses, stream=(on_delta is not None))
        req_url, headers, ext = req["url"], dict(req["headers"]), {}
        if config.provider == "custom" and httpx.AsyncClient is _ORIG_ASYNC_CLIENT:
            req_url, host_hdr, ext = _ce.pin_custom_url(req_url)
            headers.update(host_hdr)
        use_env = False if (use_resp or config.provider == "custom") else (not is_loopback_url(req["url"]))
        detach = attach_current_task() if is_browser or use_resp else None
        try:
            async with httpx.AsyncClient(timeout=req["timeout"], trust_env=use_env, follow_redirects=False) as client:
                data, st_text, st_think, unsupported = await _execute_request(client, req_url, req, headers, {"extensions": ext} if ext else {}, config=config, tools=tools, is_browser=is_browser, may_send=may_send, est_tokens=est_tokens, cost=cost, on_delta=on_delta)
        finally:
            if detach is not None:
                detach()
        if unsupported or data is None:
            return {"tools_unsupported": True}
        parsed = _tr.parse_responses_result(data, {tool["function"]["name"] for tool in tools}, max_calls=4 if is_browser else 12) if use_resp else _tr.parse_tool_response(config.provider, data, allow_text_tool_calls=allow_text_tool_calls)
        parsed.update({k: True for k, flag in (("streamed", st_text), ("thinking_streamed", st_think)) if flag})
        u: dict[str, Any] = parsed["usage"] if isinstance(parsed.get("usage"), dict) else {}
        in_t, out_t = int(u.get("prompt_tokens") or est_tokens), int(u.get("completion_tokens") or 128)
        _budget.reconcile_budget(config.provider, est_tokens, cost, in_t + out_t, _budget.estimate_tokens_cost(in_t, out_t, config.provider))
        record_audit_event(data_root(), "harness_step", provider=config.provider, model=model, external_egress=config.provider not in {_prov.BUILTIN_PROVIDER, _prov.OLLAMA_PROVIDER} and not is_loopback_url(req["url"]), detail=f"tools={len(parsed['tool_calls'])}, cache={int(u.get('cache_read_tokens') or 0)}")
        return parsed
