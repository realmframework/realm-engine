"""Unit tests for the single-source-of-truth provider capability matrix and message sanitizers."""

from __future__ import annotations

import re

import pytest

from core import harness_context, provider_caps, provider_http, tool_payloads


@pytest.mark.parametrize(("provider", "model", "expected"), [
    ("openai", "gpt-6.2-astra", True), ("openai", "gpt-6.2-sol", True), ("openai", "gpt-6-astra", True),
    ("openai", "gpt-6.1-sol", True), ("openai", "gpt-6.1-terra", True), ("openai", "gpt-6-luna", True),
    ("openai", "gpt-5.6", True), ("openai", "gpt-5.6-terra", True), ("openai", "gpt-5.5-pro", True),
    ("openai", "gpt-5.4-pro", True), ("openai", "gpt-5-pro", True), ("openai", "o3-pro", True),
    ("openai", "gpt-5.3-codex", True), ("openai", "gpt-5", False), ("openai", "gpt-5.4-mini", False),
    ("openai", "chat-latest", False), ("openai", "gpt-4.1", False), ("openai", "o3-mini", False),
    ("xai", "grok-4.3", True), ("xai", "grok-4.5", True), ("xai", "grok-4.6", True), ("xai", "grok-4.7", True),
    ("xai", "grok-4", False), ("xai", "grok-4-1-fast-non-reasoning", False), ("xai", "grok-3-mini", False),
    ("anthropic", "claude-opus-5-5", False), ("kimi", "kimi-k3.1-pro", False), ("gemini", "gemini-4-neon", False),
])
def test_uses_responses_api_matrix(provider: str, model: str, expected: bool) -> None:
    assert provider_caps.uses_responses_api(provider, model) is expected


@pytest.mark.parametrize(("provider", "model", "expected"), [
    ("anthropic", "claude-haiku-5-5", False), ("anthropic", "claude-sonnet-5-5", False),
    ("anthropic", "claude-opus-5-5", False), ("anthropic", "claude-fable-5-2", False),
    ("anthropic", "claude-opus-4-7", False), ("anthropic", "claude-opus-4-8", False),
    ("anthropic", "claude-opus-4-6", True), ("anthropic", "claude-haiku-4-5-20251001", True),
    ("openai", "gpt-6.2-astra", False), ("openai", "gpt-5.4-mini", False), ("openai", "o3-mini", False),
    ("openai", "chat-latest", False), ("openai", "gpt-5.4-chat-latest", False), ("openai", "gpt-4.1", True),
    ("kimi", "kimi-k3.1-pro", False), ("kimi", "kimi-k2.5", False), ("kimi", "kimi-k2-thinking", False),
    ("kimi", "kimi-k2-0905-preview", True), ("deepseek", "deepseek-v4-pro", False),
    ("deepseek", "deepseek-flash", False), ("deepseek", "deepseek-reasoner", False), ("deepseek", "deepseek-chat", True),
    ("gemini", "gemini-4-neon", False), ("gemini", "gemini-4-hydrogen", False), ("gemini", "gemini-3.8-flash", True),
    ("xai", "grok-4.7", False), ("xai", "grok-4.3", False), ("xai", "grok-4-1-fast-non-reasoning", True),
    ("mistral", "mistral-large-4", True), ("ollama", "qwen3:8b", True), ("builtin", "compact-qwen35-4b", True),
])
def test_supports_temperature_matrix(provider: str, model: str, expected: bool) -> None:
    assert provider_caps.supports_temperature(provider, model) is expected


@pytest.mark.parametrize(("provider", "model", "effort", "default_req", "expected"), [
    ("kimi", "kimi-k3.1-pro", "medium", True, "high"),
    ("kimi", "kimi-k3.1-pro", None, True, "low"),
    ("kimi", "kimi-k3.1-pro", "max", False, "max"),
    ("kimi", "kimi-k2.5", "high", True, None),
    ("xai", "grok-4.3", "high", True, "medium"),
    ("xai", "grok-4.3", "max", True, "medium"),
    ("xai", "grok-4.7", "max", True, "high"),
    ("xai", "grok-4.7", "medium", True, "medium"),
    ("xai", "grok-3-mini", "medium", False, "high"),
    ("xai", "grok-3-mini", "low", False, "low"),
    ("xai", "grok-4-1-fast-non-reasoning", "high", True, None),
    ("openai", "gpt-6.2-astra", "max", True, "max"),
    ("openai", "gpt-5.4-mini", "max", False, "high"),
    ("openai", "o3-mini", "max", False, "high"),
    ("openai", "chat-latest", "high", True, None),
    ("deepseek", "deepseek-v4-pro", "medium", False, "medium"),
    ("deepseek", "deepseek-flash", None, True, "low"),
    ("deepseek", "deepseek-chat", "high", True, None),
    ("gemini", "gemini-4-neon", "max", False, "high"),
    ("gemini", "gemini-3.8-flash", "low", False, "low"),
    ("mistral", "mistral-large-4", "max", False, "high"),
    ("mistral", "mistral-small-2603", "medium", False, "medium"),
    ("mistral", "ministral-14b-2512", "high", False, None),
])
def test_normalize_reasoning_effort_matrix(
    provider: str, model: str, effort: str | None, default_req: bool, expected: str | None,
) -> None:
    assert provider_caps.normalize_reasoning_effort(provider, model, effort, default_if_required=default_req) == expected


def test_mistral_tool_ids_and_names_are_normalized_and_paired() -> None:
    msgs = [
        {"role": "user", "content": "Check file"},
        {"role": "assistant", "content": "", "tool_calls": [
            {"id": "auto_verify_1", "type": "function", "function": {"name": "read_file", "arguments": "{}"}},
            {"id": "test00001", "type": "function", "function": {"name": "git_status", "arguments": "{}"}},
        ]},
        {"role": "tool", "tool_call_id": "auto_verify_1", "content": "ok"},
        {"role": "tool", "tool_call_id": "test00001", "content": "clean"},
    ]
    sanitized = tool_payloads.sanitize_openai_messages(msgs, "mistral", "mistral-large-4")
    c0, c1 = sanitized[1]["tool_calls"]
    assert re.match(r"^[a-zA-Z0-9]{9}$", c0["id"]) and c0["id"] == sanitized[2]["tool_call_id"]
    assert sanitized[2]["name"] == "read_file"
    assert c1["id"] == "test00001" == sanitized[3]["tool_call_id"] and sanitized[3]["name"] == "git_status"


def test_anthropic_tool_messages_merge_same_role_and_sanitize_ids() -> None:
    msgs = [
        {"role": "system", "content": "  "},
        {"role": "assistant", "content": "leading dropped"},
        {"role": "user", "content": "first"},
        {"role": "user", "content": "second"},
        {"role": "assistant", "content": "", "tool_calls": [
            {"id": "bad id/1!", "type": "function", "function": {"name": "read_file", "arguments": '{"path":"a.py"}'}},
        ]},
        {"role": "tool", "tool_call_id": "bad id/1!", "content": "file body"},
        {"role": "user", "content": "follow up"},
    ]
    sys_blocks, ant_msgs = tool_payloads.to_anthropic_messages(msgs)
    assert sys_blocks == []
    assert [m["role"] for m in ant_msgs] == ["user", "assistant", "user"]
    assert ant_msgs[0]["content"] == "first\n\nsecond"
    use_id = ant_msgs[1]["content"][0]["id"]
    assert re.match(r"^[a-zA-Z0-9_-]+$", use_id)
    assert ant_msgs[2]["content"][0] == {"type": "tool_result", "tool_use_id": use_id, "content": "file body"}
    assert ant_msgs[2]["content"][1] == {"type": "text", "text": "follow up"}


def test_trim_agent_messages_never_splits_tool_call_groups() -> None:
    msgs: list[dict[str, object]] = [
        {"role": "system", "content": "sys"},
        {"role": "user", "content": "goal"},
        {"role": "user", "content": "old " + ("x" * 200)},
        {"role": "assistant", "content": "old reply"},
        {"role": "assistant", "content": "", "tool_calls": [{"id": "c1", "type": "function", "function": {"name": "read_file", "arguments": "{}"}}]},
        {"role": "tool", "tool_call_id": "c1", "name": "read_file", "content": "result body"},
        {"role": "assistant", "content": "next"},
    ]
    trimmed = harness_context.trim_agent_messages(msgs, max_chars=100, keep_tail=2)
    roles = [m["role"] for m in trimmed]
    tool_idx = roles.index("tool")
    assert trimmed[tool_idx - 1]["role"] == "assistant" and trimmed[tool_idx - 1].get("tool_calls")


def test_responses_stream_and_text_helpers() -> None:
    assert provider_http.extract_responses_stream_chunk({"type": "response.output_text.delta", "delta": "Hi"}) == ("Hi", "", {})
    assert provider_http.extract_responses_stream_chunk({"type": "response.reasoning_summary_text.delta", "delta": "Plan"}) == ("", "Plan", {})
    _, _, usage = provider_http.extract_responses_stream_chunk({"type": "response.completed", "response": {"usage": {"input_tokens": 11, "output_tokens": 7, "input_tokens_details": {"cached_tokens": 3}}}})
    assert usage == {"prompt_tokens": 11, "completion_tokens": 7, "cache_read_tokens": 3}
    assert provider_http.extract_responses_text({"output": [{"type": "message", "content": [{"type": "output_text", "text": '{"answer":"ok"}'}]}]}) == '{"answer":"ok"}'
