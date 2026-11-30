"""Select the provider protocol for a browser turn and handle text-only gateways."""

from __future__ import annotations

import inspect
import re
from collections.abc import Awaitable, Callable
from typing import Any

import httpx

from core.cancellation import check_cancelled
from core.contracts import TutorConfig
from core.policy import is_provider_allowed
from core.provider_caps import LOCAL_TEXT_TOOL_PROVIDERS, uses_responses_api
from core.tool_messages import fold_unavailable_reasoning_history, text_tool_messages

CallToolsFn = Callable[..., Awaitable[dict[str, Any]]]
DeltaCallback = Callable[[str, str], Awaitable[None]]
_BROWSER_ACCESS_CHANGED = "Browser access changed while the request was running."
_TEXT_FALLBACK_PROVIDERS = LOCAL_TEXT_TOOL_PROVIDERS


def browser_uses_responses(config: TutorConfig) -> bool:
    return uses_responses_api(config.provider, config.model)


def _accepts_on_delta(call_tools: CallToolsFn) -> bool:
    try:
        params = inspect.signature(call_tools).parameters
    except (TypeError, ValueError):
        return False
    return "on_delta" in params or any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values())


async def request_browser_step(
    call_tools: CallToolsFn, messages: list[dict[str, Any]], tools: list[dict[str, Any]],
    config: TutorConfig, temperature: float, max_tokens: int, browser_allowed: Callable[[], bool],
    *, on_delta: DeltaCallback | None = None,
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
        native_opts = {**options, "on_delta": on_delta} if (on_delta is not None and _accepts_on_delta(call_tools)) else options
        result = await call_tools(messages, tools, config, temperature=temperature, max_tokens=max_tokens, **native_opts)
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


async def request_harness_step(
    call_tools: CallToolsFn, messages: list[dict[str, Any]], tools: list[dict[str, Any]],
    config: TutorConfig, *, temperature: float = 0.2, max_tokens: int = 2048, text_mode: bool = False,
) -> tuple[dict[str, Any], bool]:
    """Run one Agent Harness or Subagent step with Kimi/DeepSeek history folding and local-only text fallback."""
    send_msgs = fold_unavailable_reasoning_history(messages) if config.provider in {"kimi", "deepseek"} else messages
    if text_mode and config.provider in _TEXT_FALLBACK_PROVIDERS:
        res = await call_tools(text_tool_messages(send_msgs, tools), [], config, temperature=temperature, max_tokens=max_tokens, allow_text_tool_calls=True)
        return ({**res, "text_tool_mode": True}, True)
    res = await call_tools(send_msgs, tools, config, temperature=temperature, max_tokens=max_tokens)
    if res.get("tools_unsupported") and config.provider in _TEXT_FALLBACK_PROVIDERS and tools:
        res = await call_tools(text_tool_messages(send_msgs, tools), [], config, temperature=temperature, max_tokens=max_tokens, allow_text_tool_calls=True)
        return ({**res, "text_tool_mode": True}, True)
    return (res, False)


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
