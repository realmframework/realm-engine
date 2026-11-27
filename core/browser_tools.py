"""Shared Built-In Browser tool schemas, intent routing & live multi-step tool loop for Chat & Copilot."""

from __future__ import annotations

import asyncio
import json
import re
from collections.abc import AsyncIterator, Callable, Mapping, Sequence
from typing import Any

from core.browser_tool_context import CallToolsFn as CallToolsFn
from core.browser_tool_context import call_browser_model
from core.browser_tool_page import (
    browser_system_note,
    format_browser_snapshot,
    manual_message,
    needs_verification,
)
from core.cancellation import check_cancelled
from core.context_meter import model_context_window
from core.contracts import TutorConfig

BrowserBridge = dict[str, Callable[..., Any]]

_EXPLICIT_BROWSER_RE = re.compile(
    r"^\s*https?://\S+\s*$"
    r"|\b(?:open|visit|go\s+to|read|summarize|check|clip|öffne|lies|abre|visita|resume)\s+(?:the\s+)?(?:url\s+)?https?://"
    r"|\b(?:use|open|in|with|im|mit|öffne|nutze|abre|usa|en)\s+"
    r"(?:(?:the|my|open|built-in|den|dem|el|mi)\s+)*(?:browser|broser|navegador)\b"
    r"|\b(?:search|look\s*up|suche|such|busca)\s+(?:(?:on|in|with|using|auf|im|mit|en)\s+)?(?:google|duckduckgo|bing|wikipedia)\b",
    re.IGNORECASE,
)
_OPEN_PAGE_RE = re.compile(
    r"\b(?:(?:this|current|active|open) (?:web\s*)?(?:page|tab|site)|"
    r"dies(?:e|em|er|en) (?:webseite|seite|tab)|esta (?:página|pestaña|web))\b",
    re.IGNORECASE,
)

BROWSER_TOOL_SCHEMAS: list[dict[str, Any]] = [
    {"type": "function", "function": {"name": "browser_read", "description": "Read the currently open page in the user's Built-In Browser (URL, title, visible text, and numbered interactive elements).", "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {"name": "browser_open", "description": "Navigate the user's Built-In Browser split pane to a public http(s) URL (for example https://www.google.com/search?q=capital+of+france or any website).", "parameters": {"type": "object", "properties": {"url": {"type": "string", "description": "Public http(s) URL to open."}}, "required": ["url"]}}},
    {"type": "function", "function": {"name": "browser_act", "description": "Scroll the open browser page to see more content. Clicking, typing and form submission require user interaction.", "parameters": {"type": "object", "properties": {"action": {"type": "string", "enum": ["scroll"]}, "delta_y": {"type": "integer", "description": "Pixels to scroll down (positive) or up (negative)."}}, "required": ["action"]}}},
    {"type": "function", "function": {"name": "browser_clip", "description": "Save the current Built-In Browser page as clean Markdown into the user's workspace.", "parameters": {"type": "object", "properties": {"filename": {"type": "string", "description": "Optional filename slug."}}}}},
]


def should_use_browser_tools(user_text: str, bridge: BrowserBridge | None) -> bool:
    """Enable live Built-In Browser tools when user asks to browse or references an open browser tab."""
    if not bridge or not user_text.strip():
        return False
    try:
        if bridge["is_local_only"]() or not bridge["is_enabled"]():
            return False
    except Exception:
        return False
    if _EXPLICIT_BROWSER_RE.search(user_text):
        return True
    if not _OPEN_PAGE_RE.search(user_text):
        return False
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
    seed[0]["content"] = str(seed[0].get("content") or "") + browser_system_note()
    status = await asyncio.to_thread(bridge["status"]) if "status" in bridge else {}
    if isinstance(status, dict) and status.get("running") and needs_verification(status):
        yield {"type": "token", "delta": manual_message(tcfg.response_language, verification=True)}
        return
    size = await asyncio.to_thread(model_context_window, tcfg.provider, tcfg.model)
    steps: list[list[dict[str, Any]]] = []
    for step in range(max_steps + 1):
        tools = BROWSER_TOOL_SCHEMAS if step < max_steps else []
        if not tools:
            seed[-1] = {**seed[-1], "content": f"{seed[-1]['content']}\nSummarize the browser evidence now."}
        parsed = await call_browser_model(seed, steps, tools, tcfg, call_tools, size, temperature, workspace_context)
        if error := parsed.get("error"):
            yield {"type": "error", "detail": error}
            return
        thought = str(parsed.get("thinking") or "").strip()
        if thought:
            yield {"type": "thinking", "delta": thought + "\n"}
        calls = (parsed.get("tool_calls") or [])[:4] if tools else []
        text = str(parsed.get("text") or "").strip()
        if not calls:
            if text:
                yield {"type": "token", "delta": text}
            return
        assistant: dict[str, Any] = {
            "role": "assistant", "content": text or None,
            "tool_calls": [{"id": c["id"], "type": "function", "function": {"name": c["name"], "arguments": json.dumps(c.get("arguments") or {})}} for c in calls],
        }
        if thought and (tcfg.provider in {"kimi", "deepseek"} or "reason" in tcfg.model.lower()):
            assistant["reasoning_content"] = thought
        group = [assistant]
        for c in calls:
            check_cancelled()
            if bridge["is_local_only"]() or not bridge["is_enabled"]():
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
