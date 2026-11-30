"""Live token + thinking streaming and telemetry for Ollama and Cloud LLM providers."""

import asyncio
import json
import time
from collections.abc import AsyncIterator
from typing import Any

import httpx
from fastapi import HTTPException

from core import custom_endpoint as _ce
from core import provider_caps as _pc
from core import provider_http as _ph
from core.audit_log import record_audit_event
from core.cancellation import attach_current_task, check_cancelled
from core.contracts import SearchResult, TutorConfig
from core.http_body import identity_headers, lines_capped
from core.logging_config import get_logger
from core.model_routing import async_ollama_slot
from core.runtime import data_root, is_loopback_url
from features.tutor_agent import budget as _budget
from features.tutor_agent import prompt_builder as _pb
from features.tutor_agent import providers as _prov
from features.tutor_agent.service import fallback_tutor_response

MAX_STREAM_SECONDS, MAX_STREAM_CHARS, _LOG = 300.0, 131_072, get_logger("streaming")
def _build_stream_request(messages: list[dict[str, str]], config: TutorConfig, temperature: float, max_tokens: int = 2048) -> tuple[str, dict[str, Any], dict[str, str], float, str]:
    url, model, api_key = _prov.resolve_endpoint(config)
    if config.provider == _prov.OLLAMA_PROVIDER:
        return url, {"model": model, "messages": messages, "stream": True, "keep_alive": "60s" if config.reasoning_effort == "low" else "90s", "options": {"temperature": temperature, "num_predict": max_tokens}}, {}, _prov.OLLAMA_TIMEOUT_SECONDS, model
    if config.provider == _prov.ANTHROPIC_PROVIDER:
        sys_text = "\n\n".join(m["content"] for m in messages if m.get("role") == "system" and m.get("content"))
        body: dict[str, Any] = {"model": model, "max_tokens": max_tokens, "stream": True, "messages": _ph.normalize_anthropic_chat_messages(messages), **({"system": [{"type": "text", "text": sys_text, "cache_control": {"type": "ephemeral"}}]} if sys_text else {}), **({"temperature": temperature} if _pc.supports_temperature(config.provider, model) else {})}
        return url, body, {"x-api-key": api_key or "", "anthropic-version": _prov.ANTHROPIC_VERSION}, _prov.REQUEST_TIMEOUT_SECONDS, model
    hdrs = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    if _pc.uses_responses_api(config.provider, model):
        return _pc.RESPONSES_URLS[config.provider], _ph.responses_chat_payload(config.provider, model, messages, max_tokens, config.reasoning_effort, stream=True), hdrs, _prov.REQUEST_TIMEOUT_SECONDS, model
    use_mct = _pc.uses_max_completion_tokens(config.provider, model)
    body = {"model": model, ("max_completion_tokens" if use_mct else "max_tokens"): max(max_tokens, 4096) if use_mct else max_tokens, "messages": messages, "stream": True, **({"stream_options": {"include_usage": True}} if config.provider in {"openai", "deepseek", _prov.BUILTIN_PROVIDER} else {}), **({"cache_prompt": True} if config.provider == _prov.BUILTIN_PROVIDER else {}), **({"temperature": temperature} if _pc.supports_temperature(config.provider, model) else {})}
    if effort := _pc.normalize_reasoning_effort(config.provider, model, config.reasoning_effort, default_if_required=(config.provider == "kimi")):
        body["reasoning_effort"] = effort
    return url, body, hdrs, (_prov.OLLAMA_TIMEOUT_SECONDS if config.provider == _prov.BUILTIN_PROVIDER else _prov.REQUEST_TIMEOUT_SECONDS), model

async def stream_messages_events(messages: list[dict[str, str]], config: TutorConfig, temperature: float | None = None, request_id: str | None = None, fallback_text: str = "", max_tokens: int = 2048) -> AsyncIterator[dict[str, object]]:
    """Yield live {type: 'thinking'|'token'|'meta'|'error'} dicts from the configured LLM provider."""
    check_cancelled()
    active_temp = config.temperature if temperature is None else temperature
    est_tokens, cost = _budget.estimate_usage(str(messages), output_tokens=max_tokens, provider=config.provider)
    est_in = max(1, est_tokens - min(max(0, max_tokens), 512))
    if denied := _budget.check_and_record_budget(config.provider, est_tokens, config.daily_cloud_request_limit, config.daily_budget_usd_limit, cost):
        yield {"type": "error", "code": 429, "detail": denied}
        return
    detach = attach_current_task(request_id)
    started, emitted_chars, think_chars, real_usage, failed, used_fallback, resolved_model, url = time.perf_counter(), 0, 0, {}, False, False, config.model, ""
    try:
        async with async_ollama_slot(config.provider, config.model):
            url, body, headers, timeout, resolved_model = await asyncio.to_thread(_build_stream_request, messages, config, active_temp, max_tokens) if config.provider == _prov.BUILTIN_PROVIDER else _build_stream_request(messages, config, active_temp, max_tokens=max_tokens)
            req_url, ext = url, {}
            if config.provider == "custom":
                req_url, host_hdr, ext = _ce.pin_custom_url(url)
                headers = {**headers, **host_hdr}
            use_env = False if config.provider == "custom" else (not is_loopback_url(url))
            stream_kw: dict[str, Any] = {"extensions": ext} if ext else {}
            async with httpx.AsyncClient(timeout=timeout, trust_env=use_env, follow_redirects=False) as client, client.stream("POST", req_url, json=body, headers=identity_headers(headers), **stream_kw) as response:
                if response.status_code in {401, 403}:
                    yield {"type": "error", "code": response.status_code, "detail": f"AI provider rejected credentials (HTTP {response.status_code}). Check your API key in Settings or switch to Local AI."}
                    return
                if response.status_code == 429:
                    yield {"type": "error", "code": 429, "detail": "AI provider rate limit or quota reached (HTTP 429). Wait a moment or switch models."}
                    return
                if response.status_code >= 400:
                    if not fallback_text:
                        yield {"type": "error", "code": response.status_code, "detail": f"AI provider returned HTTP {response.status_code}{await _ph.read_stream_error_detail(response)}. Check model settings or try again."}
                        return
                    emitted_chars, used_fallback = len(fallback_text), True
                    yield {"type": "token", "delta": fallback_text}
                else:
                    async for raw_line in lines_capped(response, timeout=MAX_STREAM_SECONDS):
                        check_cancelled()
                        if emitted_chars + think_chars >= MAX_STREAM_CHARS:
                            break
                        if not (line := raw_line.strip()):
                            continue
                        if config.provider != _prov.OLLAMA_PROVIDER:
                            if not line.startswith("data:"):
                                continue
                            if not (line := line[5:].strip()) or line == "[DONE]":
                                break
                        try:
                            chunk_json = json.loads(line)
                        except ValueError:
                            continue
                        if not isinstance(chunk_json, dict):
                            continue
                        if stream_err := _pb.extract_stream_error(chunk_json):
                            failed = True
                            yield {"type": "error", "code": 502, "detail": stream_err}
                            return
                        content, thinking, usage = _pb.extract_stream_chunk(config.provider, chunk_json)
                        real_usage.update(usage)
                        if thinking:
                            think_chars += len(thinking)
                            yield {"type": "thinking", "delta": thinking}
                        if content:
                            emitted_chars += len(content)
                            yield {"type": "token", "delta": content}
                        if config.provider == _prov.OLLAMA_PROVIDER and chunk_json.get("done"):
                            break
    except (asyncio.CancelledError, InterruptedError) as exc:
        raise InterruptedError("Generation stopped by user.") from exc
    except HTTPException as exc:
        failed = True
        yield {"type": "error", "code": exc.status_code, "detail": str(exc.detail)}
        return
    except (httpx.HTTPError, TimeoutError, ValueError, KeyError, TypeError) as exc:
        _LOG.warning("Provider stream interrupted (%s/%s): %s", config.provider, resolved_model, type(exc).__name__)
        if emitted_chars == 0 and fallback_text:
            emitted_chars, used_fallback = len(fallback_text), True
            yield {"type": "token", "delta": fallback_text}
        else:
            failed = True
            yield {"type": "error", "code": 400 if isinstance(exc, ValueError) else 503, "detail": str(exc) if isinstance(exc, ValueError) and str(exc) else "Connection to the AI provider was interrupted before completion."}
            return
    finally:
        detach()
        if used_fallback or (emitted_chars == 0 and think_chars == 0 and not real_usage):
            _budget.reconcile_budget(config.provider, est_tokens, cost, 0, 0.0, refund_request=True)
        else:
            rec_in, rec_out = int(real_usage.get("prompt_tokens") or est_in), int(real_usage.get("completion_tokens") or max(1, (emitted_chars + think_chars + 3) // 4))
            _budget.reconcile_budget(config.provider, est_tokens, cost, rec_in + rec_out, _budget.estimate_tokens_cost(rec_in, rec_out, config.provider))
    if failed:
        return
    elapsed_ms, out_tokens, in_tokens = max(1, int((time.perf_counter() - started) * 1000)), int(real_usage.get("completion_tokens") or max(1, (emitted_chars + 3) // 4)), int(real_usage.get("prompt_tokens") or est_in)
    record_audit_event(data_root(), "ai_query", provider=config.provider, model=resolved_model, external_egress=config.provider not in {_prov.BUILTIN_PROVIDER, _prov.OLLAMA_PROVIDER} and not is_loopback_url(url), detail=f"in={in_tokens}, out={out_tokens}, ms={elapsed_ms}")
    yield {"type": "meta", "provider": config.provider, "model": resolved_model, "prompt_tokens": in_tokens, "completion_tokens": out_tokens, "cache_read_tokens": int(real_usage.get("cache_read_tokens") or 0), "thinking_tokens": max(0, (think_chars + 3) // 4), "duration_ms": elapsed_ms, "tokens_per_sec": round(out_tokens / max(0.05, elapsed_ms / 1000.0), 1)}
async def stream_tutor_events(question: str, results: list[SearchResult], config: TutorConfig | None = None, history: list[tuple[str, str]] | None = None, temperature: float | None = None, request_id: str | None = None, compacted_summary: str = "", attached_notes: list[dict[str, str]] | None = None, format_instruction: str = "", free_chat: bool = False, persona_instruction: str = "", web_search_requested: bool = False) -> AsyncIterator[dict[str, object]]:
    tutor_config = config or TutorConfig()
    messages = _pb.build_stream_messages(question, results, history=history, response_language=tutor_config.response_language, compacted_summary=compacted_summary, attached_notes=attached_notes, format_instruction=format_instruction, free_chat=free_chat, persona_instruction=persona_instruction, web_search_requested=web_search_requested)
    async for ev in stream_messages_events(messages, tutor_config, temperature=temperature, request_id=request_id, fallback_text="" if free_chat else fallback_tutor_response(question, results).answer):
        yield ev
async def stream_tutor_tokens(question: str, results: list[SearchResult], config: TutorConfig | None = None, history: list[tuple[str, str]] | None = None, temperature: float | None = None, request_id: str | None = None) -> AsyncIterator[str]:
    async for ev in stream_tutor_events(question, results, config=config, history=history, temperature=temperature, request_id=request_id):
        if ev.get("type") == "token" and ev.get("delta"):
            yield str(ev["delta"])
