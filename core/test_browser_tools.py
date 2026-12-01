"""Tests for shared Built-In Browser agent tools (capability gate, taint stripping, live streaming & safety)."""

from __future__ import annotations

import asyncio
from typing import Any

from core import browser_tools
from core.browser_tool_page import (
    browser_system_note,
    format_browser_snapshot,
    strip_copilot_action_protocol,
)
from core.contracts import TutorConfig


def _bridge(*, enabled: bool = True, local_only: bool = False, running: bool = True) -> tuple[browser_tools.BrowserBridge, list[str]]:
    log: list[str] = []

    def _nav(url: str) -> dict[str, object]:
        log.append(f"nav:{url}")
        return {"url": url, "title": "Google Search", "text": "Capital of France is Paris.", "targets": []}

    def _read() -> dict[str, object]:
        log.append("read")
        return {"url": "https://www.google.com/", "title": "Google", "text": "Google Search", "targets": [{"index": 1, "tag": "textarea", "label": "Search", "x": 400, "y": 320, "href": ""}]}

    def _act(action: str, idx: int, text: str, key: str, dy: int) -> dict[str, object]:
        log.append(f"act:{action}:{idx}:{text}:{key}:{dy}")
        return {"url": "https://www.google.com/search?q=capital+of+france", "title": "capital of france - Google Search", "text": "Paris is the capital and largest city of France.", "targets": []}

    return {
        "is_enabled": lambda: enabled,
        "is_local_only": lambda: local_only,
        "status": lambda: {"running": running, "url": "https://www.google.com/" if running else "", "title": "Google" if running else ""},
        "navigate": _nav,
        "read": _read,
        "act": _act,
        "clip": lambda fn: {"path": f"clips/{fn or 'page'}.md", "bytes": 42},
    }, log


def test_browser_availability_taint_stripping_and_redirect_unwrap() -> None:
    on_open, _ = _bridge(enabled=True, local_only=False, running=True)
    on_closed, _ = _bridge(enabled=True, local_only=False, running=False)
    locked, _ = _bridge(enabled=True, local_only=True, running=True)
    disabled, _ = _bridge(enabled=False, local_only=False, running=True)

    assert browser_tools.is_browser_available(on_open) is True
    assert browser_tools.is_browser_available(on_closed) is True
    assert browser_tools.is_browser_available(locked) is False
    assert browser_tools.is_browser_available(disabled) is False
    assert browser_tools.is_browser_available(None) is False

    base_sys = (
        "You are Saga.\n\nACTION PROTOCOL:\n- Emit <copilot_action>{...}</copilot_action>.\n"
        + browser_system_note(open_url="https://www.google.com/", open_title="Google")
    )
    stripped = strip_copilot_action_protocol(base_sys)
    assert "ACTION PROTOCOL:" not in stripped and "NEVER emit <copilot_action> tags" in stripped
    assert "BUILT-IN BROWSER TOOLS (LIVE):" in stripped
    plain = "You are Saga.\n\nNo protocol here."
    assert strip_copilot_action_protocol(plain) == plain

    snap = format_browser_snapshot({
        "url": "https://html.duckduckgo.com/html/?q=niflheim+records", "title": "DDG", "text": "Results",
        "targets": [
            {"index": 1, "label": "Niflheim Records", "href": "//duckduckgo.com/l/?uddg=https%3A%2F%2Fniflheimrecords.com%2F&rut=abc"},
            {"index": 2, "label": "Google Redirect", "href": "https://www.google.com/url?q=https%3A%2F%2Fexample.org%2Fpage&sa=U"},
        ],
    })
    assert "href=https://niflheimrecords.com/" in snap and "duckduckgo.com/l/" not in snap
    assert "href=https://example.org/page" in snap and "google.com/url" not in snap


def test_run_browser_tool_loop_streams_live_deltas_without_duplication() -> None:
    bridge, log = _bridge(enabled=True, local_only=False, running=True)
    step = {"n": 0}

    async def _streaming_call_tools(
        messages: list[dict[str, Any]], tools: list[dict[str, Any]], cfg: TutorConfig, *, on_delta: Any = None, **_kw: Any,
    ) -> dict[str, Any]:
        _ = (cfg, tools)
        step["n"] += 1
        if step["n"] == 1:
            assert "BUILT-IN BROWSER TOOLS" in str(messages[0]["content"])
            await on_delta("thinking", "Reading tab.")
            return {"text": "", "thinking": "Reading tab.", "thinking_streamed": True, "tool_calls": [{"id": "tc1", "name": "browser_read", "arguments": {}}], "usage": {}}
        assert "<untrusted_reach_webpage" in str(messages[-1]["content"])
        await on_delta("token", "Live ")
        await on_delta("token", "Paris.")
        return {"text": "Live Paris.", "thinking": "", "streamed": True, "tool_calls": [], "usage": {}}

    async def _collect() -> list[dict[str, Any]]:
        return [ev async for ev in browser_tools.run_browser_tool_loop([{"role": "system", "content": "You are Saga."}, {"role": "user", "content": "check open tab"}], TutorConfig(provider="ollama", model="test"), _streaming_call_tools, bridge)]

    events = asyncio.run(_collect())
    assert log == ["read"]
    assert [ev["delta"] for ev in events if ev.get("type") == "thinking"] == ["Reading tab."]
    assert [ev["delta"] for ev in events if ev.get("type") == "token"] == ["Live ", "Paris."]


def test_native_browser_registry_and_dom_interact_js_builders() -> None:
    from core import native_browser as nb

    assert nb.is_available() is False
    bounds_seen: list[tuple[object, ...]] = []
    nb.register_provider({
        "is_running": lambda: True,
        "snapshot": lambda: {"running": True, "native": True, "browser_name": "WebKit Native", "viewport_w": 720, "viewport_h": 820, "url": "https://example.com", "title": "Example", "screenshot_b64": ""},
        "set_bounds": lambda *a: bounds_seen.append(a),
        "navigate": lambda u: (u, "Example"),
        "nav_step": lambda _a: None,
        "refresh_meta": lambda: ("https://example.com", "Example"),
        "interact": lambda *_a: None,
        "extract_rendered_dom": lambda: {"url": "https://example.com", "title": "Example", "raw_html": "<html></html>"},
        "extract_interactive_elements": lambda: {"url": "https://example.com", "title": "Example", "text": "Hi", "targets": []},
        "close": lambda: None,
    })
    try:
        assert nb.is_available() is True and nb.is_running() is True
        assert nb.snapshot()["native"] is True
        assert nb.set_bounds(True, 500, 90, 720, 820, "dark") is True
        assert bounds_seen == [(True, 500.0, 90.0, 720.0, 820.0, "dark")]
        assert "requestSubmit" in nb.build_dom_interact_js("key", key="Enter")
        assert "HTMLInputElement" in nb.build_dom_interact_js("type", text="capital of france")
        assert "elementFromPoint" in nb.build_dom_interact_js("click", x=400, y=300)
    finally:
        nb.register_provider(None)
    assert nb.is_available() is False


def test_reasoning_tool_payload_sanitizer_and_live_pointer_overlay_fx() -> None:
    import httpx

    from core import browser_fx
    from core import tool_payloads as tp

    msgs = [
        {"role": "assistant", "content": "", "reasoning_content": "Inspect Google first", "tool_calls": [{"id": "t1", "type": "function", "function": {"name": "browser_read", "arguments": "{}"}}]},
        {"role": "tool", "tool_call_id": "t1", "name": "browser_read", "content": "ok"},
    ]
    kimi_out = tp.sanitize_openai_messages(msgs, "kimi", "kimi-k3")
    assert kimi_out[0]["content"] == "" and kimi_out[0]["reasoning_content"] == "Inspect Google first"
    openai_out = tp.sanitize_openai_messages(msgs, "openai", "gpt-4o")
    assert "reasoning_content" not in openai_out[0] and openai_out[0]["content"] is None
    bad_resp = httpx.Response(400, json={"error": {"message": "reasoning_content is missing"}})
    assert "reasoning_content is missing" in tp.extract_provider_error_detail(bad_resp)
    fx_js = browser_fx.build_agent_overlay_js("click", 320, 180, "Clicking Search")
    assert "__realm_agent_fx" in fx_js and "pointer-events:none" in fx_js and "Clicking Search" in fx_js
