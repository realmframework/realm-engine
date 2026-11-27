"""Fit browser conversations to the selected model without splitting tool-call groups."""

from __future__ import annotations

import json
from collections.abc import Awaitable, Callable, Sequence
from typing import Any

import httpx
from fastapi import HTTPException

from core.cancellation import check_cancelled
from core.contracts import TutorConfig
from core.net_security import scrub_secrets

CallToolsFn = Callable[..., Awaitable[dict[str, Any]]]
_OVERSIZE = ("available context size", "context_length_exceeded", "maximum context length", "prompt is too long")
_RESPONSES_TOOL_MODELS = ("gpt-6.2-sol", "gpt-6.2-astra")
_MODEL_MESSAGES = {
    "en": "The selected model ({model}) needs OpenAI’s Responses API for browser tools. Choose a model that supports browser tools and try again.",
    "de": "Das gewählte Modell ({model}) benötigt für Browser-Werkzeuge die OpenAI Responses API. Wähle ein anderes Modell und versuche es erneut.",
    "es": "El modelo seleccionado ({model}) necesita la API Responses de OpenAI para usar herramientas del navegador. Elige otro modelo e inténtalo de nuevo.",
}
_FINAL_BROWSER_REQUEST = "Summarize the browser evidence now."
_LIMIT_MESSAGES = {
    "en": "This browser request is too long for the selected model. Shorten the request or choose a model with a larger context window.",
    "de": "Diese Browser-Anfrage ist für das gewählte Modell zu lang. Kürze die Anfrage oder wähle ein Modell mit größerem Kontextfenster.",
    "es": "Esta solicitud del navegador es demasiado larga para el modelo elegido. Acórtala o elige un modelo con una ventana de contexto mayor.",
}


def _cost(value: object) -> int:
    # JSON bytes account for tool schemas, escaped arguments, and dense or multilingual content.
    return (len(json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8", errors="replace")) + 2) // 3


def _messages_cost(messages: Sequence[dict[str, Any]]) -> int:
    return _cost(messages) + 12 * len(messages)


def _shorten_results(group: list[dict[str, Any]], budget: int) -> list[dict[str, Any]]:
    count = len(group) - 1
    if count <= 0:
        return group
    empty = [group[0], *({**item, "content": ""} for item in group[1:])]
    per_result = max(0, (budget - _messages_cost(empty) - 16) * 3 // count)
    for item, original in zip(empty[1:], group[1:], strict=True):
        text = str(original.get("content") or "")
        if len(text.encode("utf-8", errors="replace")) <= per_result:
            item["content"] = text
            continue
        ending = "\n… [page excerpt shortened]"
        if text.startswith("<untrusted_reach_webpage"):
            ending += "\n</untrusted_reach_webpage>"
        prefix = text.encode("utf-8", errors="replace")[:max(0, per_result - 2 * len(ending))].decode("utf-8", errors="ignore")
        item["content"] = prefix + ending if prefix else ""
    return empty


def fit_messages(
    seed: list[dict[str, Any]],
    steps: list[list[dict[str, Any]]],
    tools: list[dict[str, Any]],
    window: int,
    reply_tokens: int,
    workspace_context: str,
) -> list[dict[str, Any]] | None:
    """Keep system instructions, the current request and the most recent browser evidence."""
    limit = window - reply_tokens - max(192, window // 10) - _cost(tools)
    system, request = dict(seed[0]), seed[-1]
    remaining = limit - _messages_cost([system, request])
    if remaining < 0:
        return None

    retained: list[list[dict[str, Any]]] = []
    for group in reversed(steps):
        if not retained and _messages_cost(group) > remaining:
            group = _shorten_results(group, remaining)
        cost = _messages_cost(group)
        if cost > remaining:
            if not retained:
                return None
            break
        retained.append(group)
        remaining -= cost

    history: list[dict[str, Any]] = []
    for i in range(len(seed) - 2, 1, -2):
        pair = seed[i - 1:i + 1]
        if [message.get("role") for message in pair] != ["user", "assistant"] or _messages_cost(pair) > remaining:
            break
        history[0:0] = pair
        remaining -= _messages_cost(pair)
    if workspace_context:
        expanded = {**system, "content": f"{system['content']}\n\n{workspace_context}"}
        if _messages_cost([expanded]) - _messages_cost([system]) <= remaining:
            system = expanded
    return [system, *history, request, *(item for group in reversed(retained) for item in group)]


def _continue_responses(seed: list[dict[str, Any]], steps: list[list[dict[str, Any]]], tools: list[dict[str, Any]], window: int, reply_tokens: int) -> list[dict[str, Any]] | None:
    # Stateless continuation needs the same prefix and every tool call followed by its result.
    payload = [*seed, *(message for group in steps for message in group)]
    if not tools:
        payload.append({"role": "user", "content": _FINAL_BROWSER_REQUEST})
    limit = window - reply_tokens - max(192, window // 10) - _cost(tools)
    return payload if _messages_cost(payload) <= limit else None


async def call_browser_model(
    seed: list[dict[str, Any]],
    steps: list[list[dict[str, Any]]],
    tools: list[dict[str, Any]],
    config: TutorConfig,
    call_tools: CallToolsFn,
    window: int,
    temperature: float,
    workspace_context: str,
) -> dict[str, Any]:
    language = config.response_language
    if tools and config.provider == "openai" and config.model.lower().startswith(_RESPONSES_TOOL_MODELS):
        return {"error": _MODEL_MESSAGES[language].format(model=scrub_secrets(config.model)[:120])}
    responses = config.provider == "openai" and config.model.lower().startswith("gpt-6.1-terra")
    continuing = bool(responses and steps)
    if not tools and not continuing:
        seed = [*seed[:-1], {**seed[-1], "content": f"{seed[-1]['content']}\n{_FINAL_BROWSER_REQUEST}"}]
    sizes = (window,) if continuing else (window, window * 3 // 4)
    for size in sizes:
        reply_tokens = min(1600 if tools else 900, size // 5)
        payload = _continue_responses(seed, steps, tools, size, reply_tokens) if continuing else fit_messages(seed, steps, tools, size, reply_tokens, workspace_context)
        if payload is None:
            break
        check_cancelled()
        try:
            options = {"use_responses": True} if responses else {}
            result = await call_tools(payload, tools, config, temperature=temperature, max_tokens=reply_tokens, **options)
            if responses and not steps:
                seed[:] = payload
            return result
        except ValueError as exc:
            if not any(marker in str(exc).lower() for marker in _OVERSIZE):
                return {"error": scrub_secrets(str(exc))[:240] or "The AI provider could not complete the browser request."}
        except HTTPException as exc:
            return {"error": scrub_secrets(str(exc.detail))[:240]}
        except (httpx.HTTPError, TimeoutError):
            return {"error": "The connection to the AI provider was interrupted. Try the browser request again."}
    return {"error": _LIMIT_MESSAGES[language]}
