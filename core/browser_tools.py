"""Shared Built-In Browser tool schemas, capability gate & live streaming tool loop for Chat & Copilot."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Callable, Mapping, Sequence
from contextlib import suppress
from typing import Any

from core import browser_tool_page as _bp
from core.browser_provider import CallToolsFn as CallToolsFn
from core.browser_tool_context import call_browser_model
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


def is_browser_available(bridge: BrowserBridge | None) -> bool:
    """Return True when Built-In Browser tools are permitted by Local-Only Lock and module policy."""
    if not bridge:
        return False
    try:
        return not bridge["is_local_only"]() and bool(bridge["is_enabled"]())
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
            st = bridge["status"]() if "status" in bridge else {}
            if isinstance(st, dict) and st.get("running") and _bp.needs_verification(st):
                return "", {"running": True, "url": str(st.get("url") or ""), "title": str(st.get("title") or ""), "action": "act", "verification_required": True}
            action = str(args.get("action") or "scroll")
            idx = int(str(args.get("target_index") or 0)) if str(args.get("target_index") or "").lstrip("-").isdigit() else 0
            dy = int(str(args.get("delta_y") or 520)) if str(args.get("delta_y") or "").lstrip("-").isdigit() else 520
            res = bridge["act"](action, idx, str(args.get("text") or ""), str(args.get("key") or "Enter"), dy)
        elif name == "browser_clip":
            clip = bridge["clip"](str(args.get("filename") or ""))
            return f"Clipped page to workspace file: {clip.get('path')} ({clip.get('bytes')} bytes).", {"running": True, "url": str(clip.get("url") or ""), "title": str(clip.get("path") or ""), "action": "clip", "verification_required": False}
        else:
            return f"Unknown browser tool: {name}", None
    except Exception as exc:
        return f"Browser tool error: {exc}", None
    if res.get("needs_approval"):
        return "", {"needs_approval": True}
    url = str(res.get("url") or "")
    return _bp.format_browser_snapshot(res, compact=compact), {
        "running": bool(url), "url": url, "title": str(res.get("title") or ""),
        "action": action, "verification_required": _bp.needs_verification(res),
    }


async def run_browser_tool_loop(
    messages: Sequence[Mapping[str, Any]], tcfg: TutorConfig, call_tools: CallToolsFn, bridge: BrowserBridge,
    *, temperature: float = 0.2, max_steps: int = 6, workspace_context: str = "", vault_priority: bool = False,
) -> AsyncIterator[dict[str, Any]]:
    """Run a live-streaming, bounded tool-capable turn while preserving complete tool-call groups."""
    seed = [dict(m) for m in messages]
    if not seed:
        return
    if seed[0].get("role") != "system":
        seed.insert(0, {"role": "system", "content": ""})
    st = await asyncio.to_thread(bridge["status"]) if "status" in bridge else {}
    running = isinstance(st, dict) and bool(st.get("running"))
    seed[0]["content"] = str(seed[0].get("content") or "") + _bp.browser_system_note(
        open_url=str(st.get("url") or "") if running else "", open_title=str(st.get("title") or "") if running else "",
        open_verification=bool(running and _bp.needs_verification(st)), vault_priority=vault_priority,
    )
    size = await asyncio.to_thread(model_context_window, tcfg.provider, tcfg.model)
    steps: list[list[dict[str, Any]]] = []

    def is_allowed() -> bool:
        return not bridge["is_local_only"]() and bool(bridge["is_enabled"]())

    for step in range(max_steps + 1):
        tools = BROWSER_TOOL_SCHEMAS if step < max_steps else []
        queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=256)

        async def _on_delta(kind: str, delta: str, _q: asyncio.Queue[dict[str, Any]] = queue) -> None:
            await _q.put({"type": kind, "delta": delta})

        task = asyncio.create_task(call_browser_model(seed, steps, tools, tcfg, call_tools, size, temperature, workspace_context, is_allowed, on_delta=_on_delta))
        try:
            while not task.done() or not queue.empty():
                if not queue.empty():
                    yield queue.get_nowait()
                    continue
                getter = asyncio.create_task(queue.get())
                done, _ = await asyncio.wait({getter, task}, return_when=asyncio.FIRST_COMPLETED)
                if getter in done:
                    yield getter.result()
                else:
                    getter.cancel()
                    with suppress(asyncio.CancelledError):
                        await getter
            parsed = await task
        finally:
            if not task.done():
                task.cancel()
                with suppress(asyncio.CancelledError, Exception):
                    await task
        if error := parsed.get("error"):
            yield {"type": "error", "detail": error}
            return
        if not parsed.get("thinking_streamed") and (thought := str(parsed.get("thinking") or "").strip()):
            yield {"type": "thinking", "delta": thought + "\n"}
        calls, text = ((parsed.get("tool_calls") or []) if tools else []), str(parsed.get("text") or "").strip()
        if not calls:
            if not parsed.get("streamed"):
                yield {"type": "token", "delta": text} if text else {"type": "error", "detail": "The AI model finished without returning an answer. Try again or switch models."}
            return
        if parsed.get("streamed"):
            yield {"type": "token", "delta": "\n\n"}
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
                    yield {"type": "token", "delta": _bp.manual_message(tcfg.response_language, verification=bool(event.get("verification_required")))}
                    return
            group.append({"role": "tool", "tool_call_id": str(c.get("id") or "tc"), "name": name, "content": out})
        seed[0]["content"] = _bp.strip_copilot_action_protocol(str(seed[0].get("content") or ""))
        steps.append(group)
