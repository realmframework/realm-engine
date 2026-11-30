"""Multi-provider native tool-calling transport with automatic <tool_call> JSON fallback for local models."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Any

import httpx

from core import tool_payloads as _tp
from core.audit_log import record_audit_event
from core.browser_provider import is_tool_schema_unsupported
from core.cancellation import attach_current_task, check_cancelled
from core.contracts import TutorConfig
from core.http_body import post_capped
from core.model_routing import async_ollama_slot
from core.runtime import data_root, is_loopback_url
from core.tool_messages import to_ollama_messages
from features.tutor_agent import budget as _budget
from features.tutor_agent import providers as _prov
from features.tutor_agent.tool_results import (
    parse_fallback_tool_calls as parse_fallback_tool_calls,
)
from features.tutor_agent.tool_results import (
    parse_responses_result,
    parse_tool_response,
)

_RESPONSES_URLS = {
    "openai": "https://api.openai.com/v1/responses",
    "xai": "https://api.x.ai/v1/responses",
}
_to_anthropic_tools = _tp.to_anthropic_tools


async def call_model_with_tools(messages: list[dict[str, Any]], tools: list[dict[str, Any]], config: TutorConfig, *, temperature: float = 0.2, max_tokens: int = 2048, use_responses: bool = False, may_send: Callable[[], bool] | None = None, allow_text_tool_calls: bool = False) -> dict[str, Any]:
    """Invoke configured local/cloud model with native tool schemas + automatic JSON fallback."""
    check_cancelled()
    if may_send is not None and not may_send():
        raise ValueError("Browser access changed while the request was running.")
    if use_responses and config.provider not in _RESPONSES_URLS:
        raise ValueError("The selected provider has no configured Responses endpoint.")
    is_browser = may_send is not None
    est_tokens, cost = _budget.estimate_usage(
        str((messages, tools)) if is_browser or use_responses else str(messages),
        output_tokens=max_tokens, provider=config.provider, output_cap=max_tokens if is_browser or use_responses else 512,
    )
    if denied := _budget.check_and_record_budget(config.provider, est_tokens, config.daily_cloud_request_limit, config.daily_budget_usd_limit, cost):
        raise ValueError(denied)
    async with async_ollama_slot(config.provider, config.model):
        url, model, api_key = await asyncio.to_thread(_prov.resolve_endpoint, config) if config.provider == _prov.BUILTIN_PROVIDER else _prov.resolve_endpoint(config)
        headers: dict[str, str] = {}
        if use_responses:
            url, timeout = _RESPONSES_URLS[config.provider], _prov.REQUEST_TIMEOUT_SECONDS
            if api_key:
                headers = {"Authorization": f"Bearer {api_key}"}
            effort = config.reasoning_effort or "low"
            if config.provider == "xai":
                if effort == "max":
                    effort = "high"
                if model.lower().startswith("grok-4.3") and effort == "high":
                    effort = "medium"
            body: dict[str, Any] = _tp.responses_tool_payload(model, messages, tools, max_tokens, effort)
        elif config.provider == _prov.ANTHROPIC_PROVIDER:
            sys_blocks, ant_msgs = _tp.to_anthropic_messages(messages)
            body = {"model": model, "max_tokens": max_tokens, "system": sys_blocks, "messages": ant_msgs}
            if not is_browser and _prov.supports_temperature(config.provider, model):
                body["temperature"] = temperature
            if tools:
                body["tools"] = _to_anthropic_tools(tools)
            headers, timeout = {"x-api-key": api_key or "", "anthropic-version": _prov.ANTHROPIC_VERSION}, _prov.REQUEST_TIMEOUT_SECONDS
        elif config.provider == _prov.OLLAMA_PROVIDER:
            ol_msgs = to_ollama_messages(messages)
            body, timeout = {"model": model, "messages": ol_msgs, "stream": False, "keep_alive": "90s", "options": {"temperature": temperature, "num_predict": max_tokens}}, _prov.OLLAMA_TIMEOUT_SECONDS
            if tools:
                body["tools"] = tools
        else:
            limit_key = "max_completion_tokens" if config.provider == "openai" and not _prov.supports_temperature(config.provider, model) else "max_tokens"
            body = {"model": model, "messages": _tp.sanitize_openai_messages(messages, config.provider, model), "stream": False, limit_key: max_tokens}
            if tools:
                body["tools"], body["tool_choice"] = tools, "auto"
            if config.provider == _prov.BUILTIN_PROVIDER:
                body["cache_prompt"] = True
            if _prov.supports_temperature(config.provider, model):
                body["temperature"] = temperature
            if config.provider == "kimi" and model.lower().startswith("kimi-k3"):
                body["reasoning_effort"] = "high" if config.reasoning_effort == "medium" else config.reasoning_effort or "low"
            elif is_browser and config.provider == "deepseek" and model.lower().startswith(("deepseek-v4", "deepseek-flash")):
                body.pop("temperature", None)
                body["reasoning_effort"] = config.reasoning_effort or "low"
            elif config.reasoning_effort and _prov.supports_reasoning_effort(config.provider, model):
                body["reasoning_effort"] = config.reasoning_effort
            if api_key:
                headers = {"Authorization": f"Bearer {api_key}"}
            timeout = _prov.OLLAMA_TIMEOUT_SECONDS if config.provider == _prov.BUILTIN_PROVIDER else _prov.REQUEST_TIMEOUT_SECONDS
        detach = attach_current_task() if is_browser or use_responses else None
        try:
            async with httpx.AsyncClient(timeout=timeout, trust_env=not use_responses and not is_loopback_url(url), follow_redirects=False) as client:
                async def post_checked() -> httpx.Response:
                    check_cancelled()
                    if may_send is not None and not may_send():
                        _budget.reconcile_budget(config.provider, est_tokens, cost, 0, 0.0, refund_request=True)
                        raise ValueError("Browser access changed while the request was running.")
                    return await post_capped(client, url, json=body, headers=headers)

                resp = await post_checked()
                for attempt in range(3):
                    delay = _tp.retry_delay_for_status(resp, attempt)
                    if delay is None:
                        break
                    steps = max(1, int(delay / 0.25))
                    for _ in range(steps):
                        check_cancelled()
                        await asyncio.sleep(delay / steps)
                    resp = await post_checked()
        finally:
            if detach is not None:
                detach()
        if resp.status_code >= 400:
            _budget.reconcile_budget(config.provider, est_tokens, cost, 0, 0.0, refund_request=True)
            if is_browser and tools and is_tool_schema_unsupported(resp):
                return {"tools_unsupported": True}
            raise ValueError(f"AI provider returned HTTP {resp.status_code} during agent step{_tp.extract_provider_error_detail(resp)}.")
        data = resp.json()
        if use_responses:
            parsed = parse_responses_result(data, {tool["function"]["name"] for tool in tools})
        else:
            parsed = parse_tool_response(config.provider, data, allow_text_tool_calls=allow_text_tool_calls)
        u: dict[str, Any] = parsed["usage"] if isinstance(parsed.get("usage"), dict) else {}
        in_t, out_t = int(u.get("prompt_tokens") or est_tokens), int(u.get("completion_tokens") or 128)
        _budget.reconcile_budget(config.provider, est_tokens, cost, in_t + out_t, _budget.estimate_tokens_cost(in_t, out_t, config.provider))
        record_audit_event(data_root(), "harness_step", provider=config.provider, model=model, external_egress=config.provider not in {_prov.BUILTIN_PROVIDER, _prov.OLLAMA_PROVIDER} and not is_loopback_url(url), detail=f"tools={len(parsed['tool_calls'])}, cache={int(u.get('cache_read_tokens') or 0)}")
        return parsed
