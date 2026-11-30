"""Single source of truth for multi-provider model capabilities, effort clamping, and tool-call IDs."""

from __future__ import annotations

import hashlib
import re

RESPONSES_URLS: dict[str, str] = {
    "openai": "https://api.openai.com/v1/responses",
    "xai": "https://api.x.ai/v1/responses",
}
LOCAL_TEXT_TOOL_PROVIDERS: frozenset[str] = frozenset({"builtin", "ollama", "custom"})

_OPENAI_REASONING_PREFIXES = ("o1", "o3", "o4", "gpt-5", "gpt-6")
_OPENAI_RESPONSES_RE = re.compile(r"^(?:gpt-6(?:[.-]|$)|gpt-5\.6(?:[.-]|$)|(?:gpt-5(?:\.\d+)?|o[134])-(?:pro|codex)(?:$|-))")
_XAI_RESPONSES_RE = re.compile(r"^grok-4\.[3-9](?:$|-)")
_ANTHROPIC_NO_TEMP_RE = re.compile(r"claude-(?:[a-z]+-)?(?:4[.-][7-9]|[5-9])(?:[.-]|$)")
_MISTRAL_ID_RE = re.compile(r"^[a-zA-Z0-9]{9}$")
_ANTHROPIC_ID_RE = re.compile(r"[^a-zA-Z0-9_-]")
_B62 = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"


def uses_responses_api(provider: str, model: str) -> bool:
    """Return True when a provider/model should use the native /v1/responses protocol."""
    low = model.strip().lower()
    if provider == "openai":
        return bool(_OPENAI_RESPONSES_RE.search(low))
    if provider == "xai":
        return bool(_XAI_RESPONSES_RE.search(low))
    return False


def uses_max_completion_tokens(provider: str, model: str) -> bool:
    """Return True when OpenAI Chat Completions expects max_completion_tokens instead of max_tokens."""
    low = model.strip().lower()
    return provider == "openai" and (
        low.startswith(_OPENAI_REASONING_PREFIXES) or low == "chat-latest" or low.endswith("-chat-latest")
    )


def supports_temperature(provider: str, model: str) -> bool:
    """Return False for reasoning/fixed-sampling models that reject or ignore custom temperature."""
    low = model.strip().lower()
    if provider == "anthropic":
        return not _ANTHROPIC_NO_TEMP_RE.search(low)
    if provider == "openai":
        return not uses_max_completion_tokens(provider, low)
    if provider == "kimi":
        return not low.startswith(("kimi-k3", "kimi-k2.5", "kimi-k2-thinking"))
    if provider == "deepseek":
        return "reasoner" not in low and not low.startswith(("deepseek-v4", "deepseek-flash"))
    if provider == "gemini":
        return not low.startswith("gemini-4")
    if provider == "xai":
        return not uses_responses_api("xai", low)
    return True


def supports_reasoning_effort(provider: str, model: str) -> bool:
    """Return True when the provider/model accepts a reasoning_effort / reasoning.effort control."""
    low = model.strip().lower()
    if provider == "openai":
        return low.startswith(_OPENAI_REASONING_PREFIXES) and "chat-latest" not in low
    if provider == "kimi":
        return low.startswith("kimi-k3")
    if provider == "deepseek":
        return low.startswith(("deepseek-v4", "deepseek-flash"))
    if provider == "xai":
        return low.startswith("grok-3-mini") or uses_responses_api("xai", low)
    if provider == "gemini":
        return low.startswith(("gemini-4", "gemini-3"))
    if provider == "mistral":
        return low.startswith(("mistral-large-4", "mistral-small-4", "mistral-small-26", "magistral"))
    return False


def normalize_reasoning_effort(
    provider: str, model: str, effort: str | None, *, default_if_required: bool = False,
) -> str | None:
    """Clamp or map reasoning_effort to values strictly accepted by the target provider/model."""
    if not supports_reasoning_effort(provider, model):
        return None
    low, eff = model.strip().lower(), (effort or "").strip().lower()
    if provider == "kimi":
        if not eff:
            return "low" if default_if_required else None
        return "high" if eff == "medium" else (eff if eff in {"low", "high", "max"} else "low")
    if provider == "xai":
        if low.startswith("grok-3-mini"):
            return None if not eff else ("low" if eff == "low" else "high")
        eff = eff or ("low" if default_if_required else "")
        if not eff:
            return None
        if low.startswith("grok-4.3"):
            return "low" if eff == "low" else "medium"
        return "high" if eff == "max" else (eff if eff in {"low", "medium", "high"} else "low")
    if provider == "openai":
        eff = eff or ("low" if default_if_required else "")
        if not eff:
            return None
        if low.startswith("gpt-6"):
            return eff if eff in {"low", "medium", "high", "max"} else "low"
        return "high" if eff == "max" else (eff if eff in {"low", "medium", "high"} else "low")
    if provider == "deepseek":
        eff = eff or ("low" if default_if_required else "")
        return (eff if eff in {"low", "medium", "high", "max"} else "low") if eff else None
    if provider in {"gemini", "mistral"}:
        if not eff:
            return None
        return "high" if eff == "max" else (eff if eff in {"low", "medium", "high"} else "low")
    return None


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
