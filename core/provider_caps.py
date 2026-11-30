"""Declarative provider registry and model capability table — single source of truth for all 10 providers."""

from __future__ import annotations

import hashlib
import re
from collections.abc import Mapping
from typing import Literal, TypedDict

from core.contracts import ProviderName

WireProtocol = Literal["openai_chat", "responses", "anthropic", "ollama"]
TokenLimitKey = Literal["max_tokens", "max_completion_tokens", "max_output_tokens"]

ANTHROPIC_VERSION = "2023-06-01"
LOCAL_TEXT_TOOL_PROVIDERS: frozenset[str] = frozenset({"builtin", "ollama", "custom"})
RESPONSES_URLS: dict[str, str] = {
    "openai": "https://api.openai.com/v1/responses",
    "xai": "https://api.x.ai/v1/responses",
}


class ProviderSpec(TypedDict):
    chat_url: str
    env_var: str
    protocol: WireProtocol
    timeout: float
    stream_usage_opt: bool
    cache_prompt: bool


class ModelCapabilities(TypedDict):
    protocol: WireProtocol
    supports_temperature: bool
    max_tokens_key: TokenLimitKey
    effort_values: tuple[str, ...]
    effort_map: dict[str, str]
    default_effort_required: bool
    stream_usage_opt: bool
    cache_prompt: bool


PROVIDER_REGISTRY: dict[ProviderName, ProviderSpec] = {
    "builtin": {"chat_url": "http://127.0.0.1/v1/chat/completions", "env_var": "", "protocol": "openai_chat", "timeout": 90.0, "stream_usage_opt": True, "cache_prompt": True},
    "ollama": {"chat_url": "", "env_var": "", "protocol": "ollama", "timeout": 90.0, "stream_usage_opt": False, "cache_prompt": False},
    "custom": {"chat_url": "", "env_var": "REALM_CUSTOM_API_KEY", "protocol": "openai_chat", "timeout": 30.0, "stream_usage_opt": False, "cache_prompt": False},
    "openai": {"chat_url": "https://api.openai.com/v1/chat/completions", "env_var": "OPENAI_API_KEY", "protocol": "openai_chat", "timeout": 30.0, "stream_usage_opt": True, "cache_prompt": False},
    "kimi": {"chat_url": "https://api.moonshot.ai/v1/chat/completions", "env_var": "MOONSHOT_API_KEY", "protocol": "openai_chat", "timeout": 30.0, "stream_usage_opt": False, "cache_prompt": False},
    "deepseek": {"chat_url": "https://api.deepseek.com/chat/completions", "env_var": "DEEPSEEK_API_KEY", "protocol": "openai_chat", "timeout": 30.0, "stream_usage_opt": True, "cache_prompt": False},
    "gemini": {"chat_url": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", "env_var": "GEMINI_API_KEY", "protocol": "openai_chat", "timeout": 30.0, "stream_usage_opt": False, "cache_prompt": False},
    "xai": {"chat_url": "https://api.x.ai/v1/chat/completions", "env_var": "XAI_API_KEY", "protocol": "openai_chat", "timeout": 30.0, "stream_usage_opt": False, "cache_prompt": False},
    "mistral": {"chat_url": "https://api.mistral.ai/v1/chat/completions", "env_var": "MISTRAL_API_KEY", "protocol": "openai_chat", "timeout": 30.0, "stream_usage_opt": False, "cache_prompt": False},
    "anthropic": {"chat_url": "https://api.anthropic.com/v1/messages", "env_var": "ANTHROPIC_API_KEY", "protocol": "anthropic", "timeout": 30.0, "stream_usage_opt": False, "cache_prompt": False},
}

# Ordered most-specific -> default per provider. Adding a new model family is one declarative row.
_MODEL_RULES: tuple[tuple[str, re.Pattern[str], Mapping[str, object]], ...] = tuple(
    (prov, re.compile(pat, re.IGNORECASE), ov)
    for prov, pat, ov in (
        ("openai", r"^gpt-6(?:[.-]|$)", {"protocol": "responses", "supports_temperature": False, "max_tokens_key": "max_output_tokens", "effort_values": ("low", "medium", "high", "max")}),
        ("openai", r"^(?:gpt-5\.6(?:[.-]|$)|(?:gpt-5(?:\.\d+)?|o[134])-(?:pro|codex)(?:$|-))", {"protocol": "responses", "supports_temperature": False, "max_tokens_key": "max_output_tokens", "effort_values": ("low", "medium", "high"), "effort_map": {"max": "high"}}),
        ("openai", r"(?:^|-)chat-latest$", {"supports_temperature": False, "max_tokens_key": "max_completion_tokens"}),
        ("openai", r"^(?:o1|o3|o4|gpt-5)", {"supports_temperature": False, "max_tokens_key": "max_completion_tokens", "effort_values": ("low", "medium", "high"), "effort_map": {"max": "high"}}),
        ("xai", r"^grok-4\.3(?:$|-)", {"protocol": "responses", "supports_temperature": False, "max_tokens_key": "max_output_tokens", "effort_values": ("low", "medium"), "effort_map": {"high": "medium", "max": "medium"}}),
        ("xai", r"^grok-4\.[4-9](?:$|-)", {"protocol": "responses", "supports_temperature": False, "max_tokens_key": "max_output_tokens", "effort_values": ("low", "medium", "high"), "effort_map": {"max": "high"}}),
        ("xai", r"^grok-3-mini", {"effort_values": ("low", "high"), "effort_map": {"medium": "high", "max": "high"}}),
        ("anthropic", r"claude-(?:[a-z]+-)?(?:4[.-][7-9]|[5-9])(?:[.-]|$)", {"supports_temperature": False}),
        ("kimi", r"^kimi-k3", {"supports_temperature": False, "effort_values": ("low", "high", "max"), "effort_map": {"medium": "high"}, "default_effort_required": True}),
        ("kimi", r"^kimi-k2(?:\.5|-thinking)", {"supports_temperature": False}),
        ("deepseek", r"^deepseek-(?:v4|flash)", {"supports_temperature": False, "effort_values": ("low", "medium", "high", "max")}),
        ("deepseek", r"reasoner", {"supports_temperature": False}),
        ("gemini", r"^gemini-4", {"supports_temperature": False, "effort_values": ("low", "medium", "high"), "effort_map": {"max": "high"}}),
        ("gemini", r"^gemini-3", {"effort_values": ("low", "medium", "high"), "effort_map": {"max": "high"}}),
        ("mistral", r"^(?:mistral-large-4|mistral-small-4|mistral-small-26|magistral)", {"effort_values": ("low", "medium", "high"), "effort_map": {"max": "high"}}),
    )
)

_MISTRAL_ID_RE = re.compile(r"^[a-zA-Z0-9]{9}$")
_ANTHROPIC_ID_RE = re.compile(r"[^a-zA-Z0-9_-]")
_B62 = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"


def resolve_model_caps(provider: str, model: str) -> ModelCapabilities:
    """Resolve effective protocol and parameter capabilities for any provider + model pair."""
    spec = PROVIDER_REGISTRY.get(provider)  # type: ignore[arg-type]
    caps: ModelCapabilities = {
        "protocol": spec["protocol"] if spec else "openai_chat",
        "supports_temperature": True,
        "max_tokens_key": "max_tokens",
        "effort_values": (),
        "effort_map": {},
        "default_effort_required": False,
        "stream_usage_opt": spec["stream_usage_opt"] if spec else False,
        "cache_prompt": spec["cache_prompt"] if spec else False,
    }
    low = model.strip().lower()
    for rule_prov, pattern, overrides in _MODEL_RULES:
        if rule_prov == provider and pattern.search(low):
            caps.update(overrides)  # type: ignore[typeddict-item]
            break
    return caps


def uses_responses_api(provider: str, model: str) -> bool:
    return resolve_model_caps(provider, model)["protocol"] == "responses"
def uses_max_completion_tokens(provider: str, model: str) -> bool:
    return resolve_model_caps(provider, model)["max_tokens_key"] == "max_completion_tokens"
def supports_temperature(provider: str, model: str) -> bool:
    return resolve_model_caps(provider, model)["supports_temperature"]
def supports_reasoning_effort(provider: str, model: str) -> bool:
    return bool(resolve_model_caps(provider, model)["effort_values"])


def normalize_reasoning_effort(
    provider: str, model: str, effort: str | None, *, default_if_required: bool = False,
) -> str | None:
    """Clamp or map reasoning_effort strictly to values accepted by the target provider/model."""
    caps = resolve_model_caps(provider, model)
    allowed = caps["effort_values"]
    if not allowed:
        return None
    eff = (effort or "").strip().lower()
    if not eff:
        return "low" if (default_if_required or caps["default_effort_required"]) else None
    mapped = caps["effort_map"].get(eff, eff)
    return mapped if mapped in allowed else allowed[0]


def mistral_tool_call_id(raw_id: str) -> str:
    """Return a deterministic 9-char alphanumeric tool_call_id satisfying Mistral's strict validator."""
    clean = (raw_id or "").strip()
    if _MISTRAL_ID_RE.match(clean):
        return clean
    num = int.from_bytes(hashlib.sha256((clean or "tc").encode("utf-8")).digest()[:8], "big")
    chars: list[str] = []
    for _ in range(9):
        num, rem = divmod(num, 62)
        chars.append(_B62[rem])
    return "".join(chars)


def anthropic_tool_call_id(raw_id: str) -> str:
    """Return a valid Anthropic tool_use_id matching ^[a-zA-Z0-9_-]+$."""
    cleaned = _ANTHROPIC_ID_RE.sub("_", (raw_id or "").strip())[:64]
    return cleaned if cleaned else "tc_0"
