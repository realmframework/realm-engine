"""Select the provider protocol for a browser turn and handle text-only gateways."""

from __future__ import annotations

import re
from collections.abc import Awaitable, Callable
from typing import Any

import httpx

from core.cancellation import check_cancelled
from core.contracts import TutorConfig
from core.policy import is_provider_allowed
from core.tool_messages import fold_unavailable_reasoning_history, text_tool_messages

CallToolsFn = Callable[..., Awaitable[dict[str, Any]]]
_BROWSER_ACCESS_CHANGED = "Browser access changed while the request was running."
_OPENAI_RESPONSES_MODELS = (
    "gpt-6.2-astra", "gpt-6.2-sol", "gpt-6-astra", "gpt-6.1-sol",
    "gpt-6.1-terra", "gpt-6-sol", "gpt-6-luna", "gpt-5.6", "gpt-5.5-pro", "gpt-5.4-pro", "gpt-5.2-pro", "gpt-5-pro",
)
_XAI_RESPONSES_MODELS = ("grok-4.3", "grok-4.5", "grok-4.6", "grok-4.7")
_TEXT_FALLBACK_PROVIDERS = frozenset({"builtin", "ollama", "custom"})


def browser_uses_responses(config: TutorConfig) -> bool:
    model = config.model.strip().lower()
    models = {"openai": _OPENAI_RESPONSES_MODELS, "xai": _XAI_RESPONSES_MODELS}
    return any(model == name or model.startswith(f"{name}-") for name in models.get(config.provider, ()))


async def request_browser_step(
    call_tools: CallToolsFn, messages: list[dict[str, Any]], tools: list[dict[str, Any]],
    config: TutorConfig, temperature: float, max_tokens: int, browser_allowed: Callable[[], bool],
) -> dict[str, Any]:
    def is_allowed() -> bool:
        return browser_allowed() and is_provider_allowed(config.provider)

    check_cancelled()
    if not is_allowed():
        return {"error": _BROWSER_ACCESS_CHANGED}
    options: dict[str, object] = {"may_send": is_allowed}
    if browser_uses_responses(config):
        options["use_responses"] = True
    if config.provider in {"kimi", "deepseek"}:
        messages = fold_unavailable_reasoning_history(messages)
    text_mode = any(message.get("text_tool_mode") for message in messages)
    if text_mode:
        result = await call_tools(text_tool_messages(messages, tools), [], config, temperature=temperature, max_tokens=max_tokens, allow_text_tool_calls=True, **options)
    else:
        result = await call_tools(messages, tools, config, temperature=temperature, max_tokens=max_tokens, **options)
        if result.get("tools_unsupported") and config.provider in _TEXT_FALLBACK_PROVIDERS and tools:
            check_cancelled()
            if not is_allowed():
                return {"error": _BROWSER_ACCESS_CHANGED}
            text_mode = True
            result = await call_tools(text_tool_messages(messages, tools), [], config, temperature=temperature, max_tokens=max_tokens, allow_text_tool_calls=True, **options)
    calls = result.get("tool_calls") or []
    names = {tool["function"]["name"] for tool in tools}
    if tools and (len(calls) > 4 or any(call.get("name") not in names for call in calls)):
        return {"error": "The model returned an unsupported browser tool request."}
    if text_mode and not calls and "<tool_call>" in str(result.get("text") or "").lower():
        return {"error": "The selected model could not produce a valid browser tool call."}
    if result.get("tools_unsupported"):
        return {"error": "This model or endpoint does not accept browser tool requests."}
    return {**result, "text_tool_mode": True} if text_mode else result


_NO_TOOLS = re.compile(
    r"\b(?:does not support (?:tool(?:s| calling)?|function calling)|"
    r"(?:tools|tool calling|function calling) (?:is |are )?(?:not supported|unsupported)|"
    r"(?:unsupported|unknown|unexpected) (?:parameter[: ]+|field[: ]+)?['\x22]?(?:tools|tool_choice)\b)",
    re.IGNORECASE,
)


def is_tool_schema_unsupported(response: httpx.Response) -> bool:
    if response.status_code not in {400, 422, 501}:
        return False
    try:
        data = response.json()
        error = data.get("error") if isinstance(data, dict) else None
        if isinstance(error, dict) and error.get("param") in ("tools", "tool_choice") and error.get("code") == "unsupported_parameter":
            return True
        message = str(error.get("message") or "") if isinstance(error, dict) else str(error or response.text[:640])
    except ValueError:
        message = response.text[:640]
    return bool(_NO_TOOLS.search(message[:640]))
