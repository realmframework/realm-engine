"""Shared Built-In Browser tool schemas, intent routing & live multi-step tool loop for Chat & Copilot."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Callable, Mapping, Sequence
from typing import Any

from core.browser_provider import CallToolsFn as CallToolsFn
from core.browser_tool_context import call_browser_model
from core.browser_tool_page import (
    browser_system_note,
    format_browser_snapshot,
    is_explicit_browser_intent,
    is_open_browser_intent,
    manual_message,
    needs_verification,
)
from core.cancellation import check_cancelled
from core.context_meter import model_context_window
from core.contracts import TutorConfig
from core.tool_messages import assistant_tool_step

BrowserBridge = dict[str, Callable[..., Any]]

BROWSER_TOOL_SCHEMAS: list[dict[str, Any]] = [
    {"type": "function", "function": {"name": "browser_read", "description": "Read the currently open page in the user's Built-In Browser (URL, title, visible text, and numbered interactive elements).", "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {"name": "browser_open", "description": "Navigate the user's Built-In Browser split pane to a public http(s) URL (for web search prefer https://html.duckduckgo.com/html/?q=your+query, or open any direct website URL).", "parameters": {"type": "object", "properties": {"url": {"type": "string", "description": "Public http(s) URL to open."}}, "required": ["url"]}}},
    {"type": "function", "function": {"name": "browser_act", "description": "Scroll the open browser page to see more content. Clicking, typing and form submission require user interaction.", "parameters": {"type": "object", "properties": {"action": {"type": "string", "enum": ["scroll"]}, "delta_y": {"type": "integer", "description": "Pixels to scroll down (positive) or up (negative)."}}, "required": ["action"]}}},
    {"type": "function", "function": {"name": "browser_clip", "description": "Save the current Built-In Browser page as clean Markdown into the user's workspace.", "parameters": {"type": "object", "properties": {"filename": {"type": "string", "description": "Optional filename slug."}}}}},
]


def should_use_browser_tools(
    user_text: str,
    bridge: BrowserBridge | None,
    *,
    browser_visible: bool = False,
    recent_messages: Sequence[str] | None = None,
) -> bool:
    """Enable live Built-In Browser tools when user asks to browse or works with an open browser pane."""
    if not bridge or not user_text.strip():
        return False
    try:
        if bridge["is_local_only"]() or not bridge["is_enabled"]():
            return False
    except Exception:
        return False
    if is_explicit_browser_intent(user_text):
        return True
    if not is_open_browser_intent(user_text, recent_messages):
        return False
    if browser_visible:
        return True
    try:
        st = bridge["status"]()
        return bool(isinstance(st, dict) and st.get("running") and st.get("url"))
    except Exception:
        return False


def _run_tool_sync(
    name: str, args: dict[str, Any], bridge: BrowserBridge, compact: bool,
) -> tuple[str, dict[str, object] | None]:
    try:
        if name == "browser_open":
            res, action = bridge["navigate"](str(args.get("url") or "")), "navigate"
        elif name == "browser_read":
            res, action = bridge["read"](), "read"
        elif name == "browser_act":
            action = str(args.get("action") or "scroll")
            idx = int(str(args.get("target_index") or 0)) if str(args.get("target_index") or "").lstrip("-").isdigit() else 0
            dy = int(str(args.get("delta_y") or 520)) if str(args.get("delta_y") or "").lstrip("-").isdigit() else 520
            res = bridge["act"](action, idx, str(args.get("text") or ""), str(args.get("key") or "Enter"), dy)
        elif name == "browser_clip":
            clip = bridge["clip"](str(args.get("filename") or ""))
            return f"Clipped page to workspace file: {clip.get('path')} ({clip.get('bytes')} bytes).", None
        else:
            return f"Unknown browser tool: {name}", None
    except Exception as exc:
        return f"Browser tool error: {exc}", None
    if res.get("needs_approval"):
        return "", {"needs_approval": True}
    url = str(res.get("url") or "")
    return format_browser_snapshot(res, compact=compact), {
        "running": bool(url), "url": url, "title": str(res.get("title") or ""),
        "action": action, "verification_required": needs_verification(res),
    }


async def run_browser_tool_loop(
    messages: Sequence[Mapping[str, Any]], tcfg: TutorConfig, call_tools: CallToolsFn, bridge: BrowserBridge,
    *, temperature: float = 0.2, max_steps: int = 6, workspace_context: str = "",
) -> AsyncIterator[dict[str, Any]]:
    """Run a bounded Live Browser conversation while preserving complete tool-call groups."""
    seed = [dict(m) for m in messages]
    if not seed:
        return
    if seed[0].get("role") != "system":
        seed.insert(0, {"role": "system", "content": ""})
    status = await asyncio.to_thread(bridge["status"]) if "status" in bridge else {}
    open_url = str(status.get("url") or "") if isinstance(status, dict) and status.get("running") else ""
    open_title = str(status.get("title") or "") if isinstance(status, dict) and status.get("running") else ""
    seed[0]["content"] = str(seed[0].get("content") or "") + browser_system_note(open_url=open_url, open_title=open_title)
    if isinstance(status, dict) and status.get("running") and needs_verification(status):
        yield {"type": "token", "delta": manual_message(tcfg.response_language, verification=True)}
        return
    size = await asyncio.to_thread(model_context_window, tcfg.provider, tcfg.model)
    steps: list[list[dict[str, Any]]] = []

    def is_allowed() -> bool:
        return not bridge["is_local_only"]() and bool(bridge["is_enabled"]())

    for step in range(max_steps + 1):
        tools = BROWSER_TOOL_SCHEMAS if step < max_steps else []
        parsed = await call_browser_model(seed, steps, tools, tcfg, call_tools, size, temperature, workspace_context, is_allowed)
        if error := parsed.get("error"):
            yield {"type": "error", "detail": error}
            return
        thought = str(parsed.get("thinking") or "").strip()
        if thought:
            yield {"type": "thinking", "delta": thought + "\n"}
        calls = (parsed.get("tool_calls") or []) if tools else []
        text = str(parsed.get("text") or "").strip()
        if not calls:
            if text:
                yield {"type": "token", "delta": text}
            else:
                yield {"type": "error", "detail": "The AI model finished without returning a browser answer. Try again or switch models."}
            return
        group = [assistant_tool_step(parsed, calls, tcfg.provider, tcfg.model)]
        for c in calls:
            check_cancelled()
            if not is_allowed():
                yield {"type": "error", "detail": "Browser access changed while the request was running."}
                return
            name, args = str(c.get("name") or ""), dict(c.get("arguments") or {})
            out, event = await asyncio.to_thread(_run_tool_sync, name, args, bridge, size <= 8192)
            if event:
                if not event.get("needs_approval"):
                    yield {"type": "browser_sync", **event}
                if event.get("verification_required") or event.get("needs_approval"):
                    yield {"type": "token", "delta": manual_message(tcfg.response_language, verification=bool(event.get("verification_required")))}
                    return
            group.append({"role": "tool", "tool_call_id": str(c.get("id") or "tc"), "name": name, "content": out})
        steps.append(group)
